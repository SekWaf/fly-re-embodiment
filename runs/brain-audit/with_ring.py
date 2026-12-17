"""Runs any of our brain test scripts unchanged, with the left-out goal-circuit contacts in (left-out-connections-PLAN.md). The strengths travel inside the brain file as "ring" = log strength of PFG, ExR3, FB6A/D onto hDeltaK; a brain file without it runs exactly as before.
The waiting time before a stimulus counts as a long rest: during a net's first step the slow synapses settle at once, after that they run at their recorded speed.
Env SHUF=1: PFG contacts scrambled exactly as nav3.py scrambled them for the shuffled refit (needed for every test of an ls/lz brain). usage: with_ring.py SCRIPT args..."""
import sys, os, runpy; SCRIPT = sys.argv[1]; ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]
import repair as R, common, torch, numpy as np
Plain, plain_build = common.Batch, common.build; ORDER = ("PFG", "ExR3", "FB6AD"); SHUF = os.environ.get("SHUF") == "1"
def scramble(pre, k):
    """What to add to the real extra-input matrix so that its PFG part becomes the scrambled one: same random stream over the same column order as nav3.py."""
    cx = np.flatnonzero((R.w.table["class"].fillna("").to_numpy(str) == "CX") & (R.ty != "EPG")); assert np.array_equal(cx[np.char.startswith(R.ty[cx], "hDeltaK")], R.K)
    D = R.contacts()["PFG"][R.K][:, cx].toarray(); g = np.random.default_rng(0); S = np.stack([g.permutation(q) for q in D.T], 1); at = np.searchsorted(cx, pre); assert np.array_equal(cx[at], pre)
    d = (S - D)[:, at]; return (k * d / np.maximum(R.tot[R.K], 1)[:, None]).astype(np.float32), float(abs(d).sum() / 2 / D.sum())
class Net(R.Repaired):
    def __init__(self, m, p, n, hold=None):
        q = getattr(m, "ring_", None); super().__init__(m, p, n, hold, k=None if q is None else dict(zip(ORDER, np.exp(q)))); self.first = True
        if q is not None and SHUF:
            d, moved = scramble(self.pre, float(np.exp(q[0]))); self.Y = self.Y + torch.as_tensor(d, device=common.DEVICE)
            if not getattr(Net, "said", False): Net.said = True; print("SCRAMBLED PFG contacts, share moved", round(moved, 2), flush=True)
    def hook(self, x):
        if self.Y is None or not self.first: return super().hook(x)
        r = x[self.pt] / self.o; self.u = self.u + .25 * (r - self.u); return self.base(x).index_add_(0, self.kt, self.Y @ self.u)
    def step(self, X, steps=4): r = super().step(X, steps); self.first = False; return r
def build(*a, **k):
    m, p = plain_build(*a, **k); load = m.load_state_dict
    def with_ring(d, *a, **k): d = dict(d); q = d.pop("ring", None); object.__setattr__(m, "ring_", None if q is None else q.cpu().numpy()); return load(d, *a, **k)
    object.__setattr__(m, "load_state_dict", with_ring); return m, p
def Split(m, p, n, hold=None):   # more than 16 conditions at once do not fit the memory share next to the extra synapses: same result, done in pieces
    if n <= 16: return Net(m, p, n, hold)
    cut = [(a, min(a + 16, n)) for a in range(0, n, 16)]; nets = [Net(m, p, b - a, None if hold is None else (hold[0], hold[1][:, a:b])) for a, b in cut]
    class Many:
        def turn(self, cells, rates):
            for q, (a, b) in zip(nets, cut): q.hold = (cells, rates[:, a:b])
        def step(self, X, steps=4): return np.concatenate([q.step(X[:, a:b], steps) for q, (a, b) in zip(nets, cut)], 1)
    return Many()
common.Batch, common.build = Split, build; sys.argv = ARGS
if __name__ == "__main__": runpy.run_path(SCRIPT, run_name="__main__")
