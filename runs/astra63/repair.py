"""Interleave full-map replays of *all v4 training recordings* with a local MB/LH calibration.

Freeze everything outside those readouts, keep the conditioned KC recurrent block,
and refit small sets of type parameters against published targets, not checkpoint activity.
"""

from runtime import HERE, build, exclusive, omit_cpu_gap, torch

# isort: split
import json
import sys
import time

import numpy as np
from rapid import graph, state
from retention import library


class Recordings:
    def __init__(self):
        self.m, p = exclusive(build)("cuda", 15.0, compact=True)
        e = library(self.m, p)
        self.e = e
        self.done = None
        w, _ = graph()
        self.kc = e["kc_idx"].cpu().numpy()
        self.groups = e["LHI"] | e["MBI"]
        keep = np.unique(
            np.r_[
                self.kc,
                np.concatenate([v.cpu().numpy() for v in self.groups.values()]),
                np.where(p.typ == "APL")[0],
            ]
        )
        self.ix = keep
        self.slot = np.full(self.m.n, -1)
        self.slot[keep] = np.arange(len(keep))
        self.slots = {k: self.slot[v.cpu().numpy()] for k, v in self.groups.items()}
        self.types, self.ti = np.unique(w.type_index[keep], return_inverse=True)
        self.incident = w.W[keep]
        L = self.incident[:, keep].tocsr()
        A = torch.sparse_csr_tensor(L.indptr, L.indices, L.data, size=L.shape)
        AT = A.transpose(0, 1).to_sparse_csr()

        class Mul(torch.autograd.Function):
            @staticmethod
            def forward(ctx, x):
                return A @ x

            @staticmethod
            def backward(ctx, g):
                return AT @ g.contiguous()

        self.mul = Mul.apply
        self.columns = [0, *e["odor_c"].values()]
        self.types_all = w.type_index
        self.names = [w.types[i] for i in self.types]
        self.names_all = w.types
        self.scales = torch.tensor([1.0, 1.0, 5.0])[:, None]
        print("calibrate", len(keep), len(self.names), len(self.kc), flush=True)

    @exclusive
    @torch.no_grad()
    def simulate(self, s):
        if self.done is not None:
            omit_cpu_gap(self.done)
        m, e = self.m, self.e
        m.load_state_dict(s)
        rs = []
        for x in e["clamp_fit"].split(15, dim=1):
            r, _ = m(
                torch.zeros(m.n, x.shape[1], device=x.device),
                80,
                clamp=(e["clamp_idx"], x),
                avg_last=20,
            )
            torch.testing.assert_close(r[e["clamp_idx"]], x, rtol=3e-5, atol=1e-5)
            rs.append(r)
        r = torch.cat(rs, 1)
        kc = r[e["kc_idx"]]
        losses = {k: float(v) for k, v in e["losses"](r).items()}
        losses["kc_mean"] = float(kc[:, 0].mean())
        losses["frac"] = float((kc[:, self.columns[1:]] - kc[:, 0:1] > 1).float().mean())
        R = r[:, self.columns].cpu().numpy()
        self.done = time.perf_counter()
        self.initial = torch.from_numpy(R[self.ix])
        self.current = torch.from_numpy(
            self.incident @ (R * s["log_out"].exp().numpy()[self.types_all, None])
        )
        self.measured = {key: self.initial[idx].mean(0).tolist() for key, idx in self.slots.items()}
        R[self.ix] = 0
        self.outside = torch.from_numpy(
            self.incident @ (R * s["log_out"].exp().numpy()[self.types_all, None])
        )
        return losses

    def local(self, params):
        G, O, B = params[:, self.ti, None].unbind()
        G = G.exp()
        O = O.exp()
        baseline = B + G * self.outside
        y = self.initial
        for _ in range(10):
            v = baseline + G * self.mul(y * O)
            y = y + 0.45 * (v.clamp(0, 200) + 0.02 * (v - v.detach()) - y)
        e = self.e
        g = {k: y[v].mean(0) for k, v in self.slots.items()}
        kc = y[self.slot[self.kc]]

        def col(name):
            return self.columns.index(e["odor_c"][name])

        lh = []
        mb = []
        for name, (a, sd, b, bsd, c, csd) in e["FRE"].items():
            r = g[name]
            lh.extend(
                [
                    (r[0] - a) / max(1.0, sd),
                    (r[col("E2-hexenal")] - r[0] - b) / max(5.0, bsd),
                    (r[col("geranyl acetate")] - r[0] - c) / max(5.0, csd),
                ]
            )
        for name, (a, sd, b, bsd) in e["MBT"].items():
            r = g[name]
            mb.extend(
                [
                    (r[0] - a) / max(1.0, sd),
                    (r[[col(x) for x in e["VRO"]]].mean() - b) / max(5.0, bsd),
                ]
            )
        frac = torch.sigmoid((kc[:, 1:] - kc[:, :1] - 1) / 0.3).mean(0)
        sparse = (torch.relu(kc[:, 0].mean() - 0.5) / 0.4) ** 2 + (
            (torch.relu(0.01 - frac) + torch.relu(frac - 0.11)) / 0.05
        ).square().mean()
        return (
            torch.stack(lh).square().mean()
            + torch.stack(mb).square().mean()
            + sparse
            + torch.relu(y - 100).square().mean() * 0.001
        )

    def fit(self, name, out, rounds=5):
        keys = ["log_gain", "log_out", "bias"]
        s = state(name)
        base = torch.stack([s[k][self.types] for k in keys])
        delta = torch.nn.Parameter(torch.zeros_like(base))
        T = torch.as_tensor(self.types)
        best = np.inf
        history = []

        # Keep the type gain-output product fixed, hence recurrent linear
        # eigenvalues inside the fitted block are unchanged by similarity.
        def params():
            a, _b, c = delta
            return base + torch.stack([a, -a, c]) * self.scales

        start = time.time()
        for i in range(rounds + 1):
            with torch.no_grad():
                for k, val in zip(keys, params()):
                    s[k][T] = val
            L = self.simulate(s)
            history.append(L)
            objective = sum(L[k] for k in ["lh", "mbon", "kc_rest", "ray", "dna02_rest", "sat"])
            print(
                name,
                i,
                round(time.time() - start, 2),
                {k: round(v, 4) for k, v in L.items()},
                flush=True,
            )
            if objective < best:
                best = objective
                best_delta = delta.detach().clone()
                torch.save(s, HERE / (out + ".pt"))
            elif objective > best * 2:
                with torch.no_grad():
                    delta.copy_(best_delta)
                break
            if i == rounds:
                break
            opt = torch.optim.Adam([delta], lr=0.024 / (1 + i * 0.35))
            for j in range(55):
                opt.zero_grad()
                loss = self.local(params()) + 0.001 * delta.square().sum()
                loss.backward()
                torch.nn.utils.clip_grad_norm_([delta], 1.0, error_if_nonfinite=True)
                opt.step()
        (HERE / (out + ".repair.json")).write_text(
            json.dumps(
                {"start": name, "loss": history, "types": self.names, "delta": best_delta.tolist()}
            )
        )

    def align(self, name, out):
        """Jointly adjust bias and gain against the two MBON rate constraints.
        Keep the post/pre product, check each update in the *full* network.
        """
        s = state(name)
        rows = []
        best = np.inf
        V = [self.columns.index(self.e["odor_c"][n]) for n in self.e["VRO"]]
        for i in range(4):
            loss = self.simulate(s)
            error = sum(loss[k] for k in ["mbon", "kc_rest", "lh", "ray", "sat", "dna02_rest"])
            rates = {
                key: [
                    round(self.measured[key][0], 3),
                    round(np.mean(np.asarray(self.measured[key])[V]), 3),
                ]
                for key in self.e["MBT"]
            }
            print(i, round(error, 3), rates, flush=True)
            rows.append({"error": error, "loss": loss, "measured": self.measured})
            if error < best:
                best = error
                torch.save(s, HERE / (out + ".pt"))
            elif error > 1.5 * best:
                break
            for key, (base, _, stim, _) in self.e["MBT"].items():
                ids = self.slots[key]
                typekeys = np.unique(self.types[self.ti[ids]])
                # Same factor for any subtypes; offset chosen to restore the measured mean rest.
                pre = (
                    self.current[ids].numpy()
                    * s["log_gain"].exp().numpy()[self.types[self.ti[ids]], None]
                )
                log = np.linspace(-1.6, 1.6, 161)
                G = np.exp(log)[:, None, None]
                drive = G * pre[None]
                lo = -np.max(drive[:, :, 0], axis=1) - 10
                hi = -np.min(drive[:, :, 0], axis=1) + 200
                for _ in range(28):
                    mid = (lo + hi) / 2
                    high = np.clip(drive[:, :, 0] + mid[:, None], 0, 200).mean(1) > base
                    hi = np.where(high, mid, hi)
                    lo = np.where(high, lo, mid)
                prediction = np.clip(drive[:, :, V] + mid[:, None, None], 0, 200).mean((1, 2))
                ix = np.argmin((prediction - stim) ** 2 + log**2)
                s["log_gain"][typekeys] += float(log[ix])
                s["log_out"][typekeys] -= float(log[ix])
                s["bias"][typekeys] = float(mid[ix])
        (HERE / (out + ".align.json")).write_text(json.dumps(rows))


if __name__ == "__main__":
    if sys.argv[1] == "align":
        Recordings().align(*sys.argv[2:])
    else:
        Recordings().fit(*sys.argv[1:])
