"""Part B of left-out-connections-PLAN.md: the practice brain plus the contacts our model left out onto hDeltaK (PFG, ExR3, FB6A/D), slow and excitatory as recorded in living flies (Lanz 2026).
Real contact counts from the male map, evened left/right like the rest of the map. Synapse timing from the same paper: decay 0.64 /s, rise 25 /s. No frozen file is changed: the extra input is added inside the brain's own input sum."""
import sys; sys.path.insert(0, "src"); sys.path.insert(0, "runs/brain-audit")
import numpy as np, scipy.sparse as sp
from pathlib import Path
from common import *
from h_compass import ph, epg, ty, w
CLASS = {"PFG": ("PFG",), "ExR3": ("ExR3",), "FB6AD": ("FB6A", "FB6D")}; A_, B_ = .64, 25.
st = lambda *t: np.flatnonzero(np.any([np.char.startswith(ty, k) for k in t], 0)); K = st("hDeltaK"); tot = np.asarray(abs(w.W).sum(1)).ravel()
def contacts(cache=OUT / "leftout_hDK.npz"):
    """(cells, cells) contact counts of the left-out inputs, one matrix per input type"""
    if not cache.exists():
        import pandas as pd, pyarrow as pa
        from fly_reembodiment.brain import malecns as M
        R = Path("C:/My Projects (AW)/fly-re-embodiment/runs/brain-feeding/native-controller-pilot/malecns-v1.0"); ids = pd.Index(np.asarray(w.table.index, np.int64)); src = np.zeros(len(ty), bool); src[st(*sum(CLASS.values(), ()))] = True; dst = np.zeros(len(ty), bool); dst[K] = True; I, J, V = [], [], []
        with pa.memory_map(str(R / M.CONNECTIONS), "r") as h:
            f = pa.ipc.open_file(h); n = f.schema.names; a, b, c = ([k for k in n if q in k][0] for q in ("pre", "post", "weight"))
            for k in range(f.num_record_batches):
                rb = f.get_batch(k); x, y, v = (rb.column(n.index(q)).to_numpy(zero_copy_only=False) for q in (a, b, c)); i, j = ids.get_indexer(x.astype(np.int64)), ids.get_indexer(y.astype(np.int64)); ok = (i >= 0) & (j >= 0); ok[ok] = src[i[ok]] & dst[j[ok]]; I.append(i[ok]); J.append(j[ok]); V.append(v[ok])
        X = sp.csr_matrix((np.concatenate(V).astype(np.float32), (np.concatenate(J), np.concatenate(I))), shape=(len(ty),) * 2); P = sp.csr_matrix((np.ones(len(ty), np.float32), (np.arange(len(ty)), w.twin)), shape=X.shape); sp.save_npz(cache, ((X + P @ X @ P.T) / 2).tocsr())
    X = sp.load_npz(cache).tocsr(); return {k: X @ sp.diags(np.isin(np.arange(len(ty)), st(*t)).astype(np.float32)) for k, t in CLASS.items()}
class Repaired(Batch):
    """Batch with the extra slow inputs. k = strength per input type (1 = a contact counts as much as one of the model's own contacts of output strength 1); shuffle = PFG contacts dealt to random hDeltaK cells."""
    def __init__(self, m, p, n, hold=None, k=None, shuffle=None):
        super().__init__(m, p, n, hold); self.k = {a: b for a, b in (k or {}).items() if b}; self.base = m.__dict__.setdefault("_plain_spmm", m.spmm); self.pre = st(*sum(CLASS.values(), ())); C_ = contacts(); Y = 0
        for c, s in self.k.items():
            D = C_[c][K][:, self.pre].toarray()
            if shuffle is not None and c == "PFG": g = np.random.default_rng(shuffle); D = np.stack([g.permutation(q) for q in D.T], 1)
            Y = Y + s * D / np.maximum(tot[K], 1)[:, None]
        self.Y = torch.as_tensor(np.asarray(Y, np.float32), device=DEVICE) if self.k else None; self.kt, self.pt = torch.as_tensor(K, device=DEVICE), torch.as_tensor(self.pre, device=DEVICE); self.u = self.du = torch.zeros(len(self.pre), n, device=DEVICE); self.o = None
    def hook(self, x):
        y = self.base(x)
        if self.Y is None: return y
        r = x[self.pt] / self.o; h = rt.STEP / 5     # rise 25 /s at a 5 ms step: five small steps keep the filter exact enough
        for _ in range(5): self.du = self.du + h * (-(A_ + B_) * self.du + A_ * B_ * (r - self.u)); self.u = self.u + h * self.du
        return y.index_add_(0, self.kt, self.Y @ self.u)   # in place: the full gate is close to the memory limit
    def step(self, X, steps=4):
        self.o = torch.exp(self.m.log_out)[self.m.type_index][self.pt].unsqueeze(1); self.m.spmm = self.hook
        try: return super().step(X, steps)
        finally: self.m.spmm = self.base
