"""Connectome-constrained rate model of the MaleCNS (D-FLY-12 A, 2026-12-11).

Wiring is fixed (signed synapse counts from the connectome). The unknown numbers are a small set of
per-cell-type values shared by the left and right copies of each type (FlyVis style):
  gain[type]  multiplies all synaptic input to cells of that type (log-parameterised, starts at 1),
  bias[type]  constant drive (resting drive), starts at 0.
Plus one global synapse scale. Dynamics: tau dv/dt = -v + bias + gain * scale * (W @ r) + I_ext,
r = clamp(relu(v), 0, rmax). Rates in spikes/s. Needs torch (the .venv-gpu environment).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

DATASET = Path(r"runs\brain-feeding\native-controller-pilot\malecns-v1.0")
CACHE = Path("runs/new-approach")


@dataclass
class Wiring:
    table: pd.DataFrame          # annotations, row order = cell index
    W: sp.csr_matrix             # post x pre, signed synapse counts (float32)
    type_index: np.ndarray       # cell -> type id (int64)
    types: list                  # type id -> name ("" for untyped cells get their own id per cell? no: "" is one id)
    side: np.ndarray             # "left" / "right" / other
    twin: np.ndarray | None = None  # evened map only: cell -> its mirror twin


def load_wiring(mirror: str | None = None, dataset: Path = DATASET) -> Wiring:
    """Load annotations and the signed weight matrix. ``mirror`` is None, "left_orns" (owner-approved
    D-FLY-11 A) or "all_orns:left|right" (diagnostic). "+even" at the end evens out the two halves
    (owner-approved D-FLY-14 A, see even_halves.py). Cached as npz per variant."""
    if mirror and mirror.endswith("+even"):
        return _load_even(mirror, dataset)
    import sys
    sys.path.insert(0, "src")
    from fly_reembodiment.brain import malecns as M

    table = M.annotations(dataset)
    tag = (mirror or "plain").replace(":", "_")
    cache = CACHE / f"W_{tag}.npz"
    tcache = CACHE / f"table_{tag}.pkl"
    if mirror is None and (CACHE / "W_malecns.npz").exists():
        W = sp.load_npz(CACHE / "W_malecns.npz") * 1e3
    elif cache.exists():
        W = sp.load_npz(cache)
        table = pd.read_pickle(tcache)
    else:
        import pyarrow as pa
        tr = pd.read_feather(dataset / M.TRANSMITTERS, columns=["body", "consensus_nt"])
        tr.body = tr.body.astype(str)
        signs = tr.set_index("body").consensus_nt.reindex(table.index).map(M.SIGNS).fillna(0).to_numpy(np.int8)
        with pa.memory_map(str(dataset / M.CONNECTIONS), "r") as h:
            pre, post, w, _ = M._signed_connections(pa.ipc.open_file(h), pd.Index(table.index.astype(np.int64)), signs)
        table = table.copy()
        for c in table.columns:
            if isinstance(table[c].dtype, pd.CategoricalDtype):
                table[c] = table[c].astype(object)
        if mirror == "left_orns":
            table, pre, post, w = M.mirror_left_orns(table, pre, post, w)[:4]
        elif mirror and mirror.startswith("all_orns:"):
            table, pre, post, w = M.mirror_all_orns(table, pre, post, w, onto=mirror.split(":")[1])[:4]
        elif mirror:
            raise ValueError(mirror)
        n = len(table)
        W = sp.csr_matrix((w.astype(np.float32), (post, pre)), shape=(n, n))
        sp.save_npz(cache, W)
        table.to_pickle(tcache)
    W = W.astype(np.float32).tocsr()
    names = table.type.fillna("").astype(str).to_numpy()
    # Untyped cells each keep their own id so they never share numbers with unrelated cells.
    keys = np.where(names == "", np.array([f"#cell{i}" for i in range(len(names))]), names)
    codes, uniques = pd.factorize(keys)
    return Wiring(table, W, codes.astype(np.int64), list(uniques), table.side.to_numpy())


def _load_even(mirror: str, dataset: Path) -> Wiring:
    from .even_halves import even_out

    tag = mirror.replace(":", "_").replace("+", "_")
    cache, tcache, tw = CACHE / f"W_{tag}.npz", CACHE / f"table_{tag}.pkl", CACHE / f"twin_{tag}.npy"
    if not (cache.exists() and tcache.exists() and tw.exists()):
        base = load_wiring(mirror.removesuffix("+even") or None, dataset)
        table, W, twin, report = even_out(base.table, base.W)
        sp.save_npz(cache, W)
        table.to_pickle(tcache)
        np.save(tw, twin)
        (CACHE / f"report_{tag}.json").write_text(json.dumps(report, indent=1))
    table, twin = pd.read_pickle(tcache), np.load(tw)
    names = table.type.fillna("").astype(str).to_numpy()
    # An untyped cell shares its numbers only with its own twin.
    first = np.minimum(np.arange(len(names)), twin)
    keys = np.where(names == "", np.array([f"#cell{i}" for i in first]), names)
    codes, uniques = pd.factorize(keys)
    return Wiring(table, sp.load_npz(cache).tocsr(), codes.astype(np.int64), list(uniques), table.side.to_numpy(), twin)


def cells(w: Wiring, type_name: str, side: str | None = None) -> np.ndarray:
    m = w.table.type.to_numpy() == type_name
    if side:
        m &= w.side == side
    return np.flatnonzero(m)


class RateBrain:
    """Torch module wrapper (constructed lazily so importing this file does not need torch)."""

    def __new__(cls, wiring: Wiring, device="cuda", scale=0.02, tau=0.02, dt=0.002, rmax=200.0, pre_gain=False, norm_in=False, inference_only=False):
        import torch
        from torch import nn

        class _RateBrain(nn.Module):
            def __init__(self):
                super().__init__()
                W = wiring.W.tocsr()
                if norm_in:  # v2 option: divide each cell's inputs by its total synapse count (gain 1 = input-weighted mean)
                    import scipy.sparse as sp
                    tot = np.asarray(abs(W).sum(1)).ravel()
                    W = (sp.diags((1.0 / np.maximum(tot, 1.0)).astype(np.float32)) @ W).astype(np.float32).tocsr()
                self.n = W.shape[0]

                def csr(M):  # int32 indices: ~2x faster than int64 on this GPU (measured 2026-12-11)
                    return torch.sparse_csr_tensor(
                        torch.from_numpy(M.indptr.astype(np.int32)), torch.from_numpy(M.indices.astype(np.int32)),
                        torch.from_numpy(M.data), size=M.shape, device=device)

                A = csr(W)
                # Whole-map forward probes do not need a second 38M-edge copy.
                AT = None if inference_only else csr(W.T.tocsr())

                class SpMM(torch.autograd.Function):  # backward with a stored transpose (torch's own is ~10x slower)
                    @staticmethod
                    def forward(ctx, x):
                        return A @ x

                    @staticmethod
                    def backward(ctx, g):
                        if AT is None:
                            raise RuntimeError('This rate brain was built for inference only')
                        return AT @ g

                self.spmm = SpMM.apply
                self.type_index = torch.from_numpy(wiring.type_index).to(device)
                nt = len(wiring.types)
                self.log_gain = nn.Parameter(torch.zeros(nt, device=device))
                self.bias = nn.Parameter(torch.zeros(nt, device=device))
                self.log_scale = nn.Parameter(torch.tensor(float(np.log(scale)), device=device))
                # optional per-presynaptic-type output strength (v2 fit, 2026-12-11); off = v1 model exactly
                self.log_out = nn.Parameter(torch.zeros(nt, device=device)) if pre_gain else None
                self.tau, self.dt, self.rmax = tau, dt, rmax

            def forward(self, I_ext, steps, record=None, clamp=None, avg_last=0, *,
                        voltage=None, return_voltage=False, leak_grad=0.0):
                """I_ext: (n, B) constant input. ``clamp`` = (index tensor, (k, B) rates): those cells' rates
                are set directly (input cells such as ORNs). Returns final rates (n, B) or, with
                ``avg_last`` = k, the mean over the last k steps; with ``record`` also a (steps, m, B) trace.
                For streaming, request a third return (the *unclipped* terminal voltage)
                and pass that back as voltage. Apply new receptor rates before the first
                synaptic multiply. Optional leak_grad is a training-only surrogate derivative.
                """
                if steps <= 0 or not 0 <= avg_last <= steps:
                    raise ValueError("Invalid integration window")
                B = I_ext.shape[1]
                g = torch.exp(self.log_gain)[self.type_index].unsqueeze(1) * torch.exp(self.log_scale)
                b = self.bias[self.type_index].unsqueeze(1)
                o = None if self.log_out is None else torch.exp(self.log_out)[self.type_index].unsqueeze(1)
                if voltage is None:
                    v = torch.zeros(self.n, B, device=I_ext.device)
                    r = torch.zeros_like(v)
                else:
                    if voltage.shape != (self.n, B):
                        raise ValueError("Wrong state size")
                    v = voltage
                    r = torch.clamp(v, 0, self.rmax)
                if clamp is not None:
                    r = r.index_copy(0, clamp[0], clamp[1])
                a = self.dt / self.tau
                trace, acc = [], 0
                for k in range(steps):
                    v = v + a * (-v + b + g * self.spmm(r if o is None else r * o) + I_ext)
                    r = torch.clamp(v, 0, self.rmax)
                    if leak_grad:
                        r = r + leak_grad * (v - v.detach())
                    if clamp is not None:
                        r = r.index_copy(0, clamp[0], clamp[1])
                    if record is not None:
                        trace.append(r[record])
                    if avg_last and k >= steps - avg_last:
                        # Streaming: integrate before dividing (e.g. 200/12 rounds).
                        # Retain original arithmetic for frozen v4 fits and checks.
                        acc = acc + (r if return_voltage else r / avg_last)
                out = acc if avg_last else r
                if avg_last and return_voltage:
                    out = acc / avg_last
                result = out, (torch.stack(trace) if record is not None else None)
                return (*result, v) if return_voltage else result

        return _RateBrain()
