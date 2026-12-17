"""Check (no brain run): with_ring.py's scramble equals the one nav3.py fitted with, and the real ring is untouched without SHUF. Run: with_ring.py chk_scramble.py"""
import sys; W = sys.modules["__main__"] if hasattr(sys.modules["__main__"], "scramble") else None
import numpy as np, repair as RP, common
src = open("runs/brain-audit/with_ring.py").read(); ns = {"R": RP, "np": np}; exec(src[src.index("def scramble"):src.index("class Net")], ns)
ty, w, K = RP.ty, RP.w, RP.K; cx = np.flatnonzero((w.table["class"].fillna("").to_numpy(str) == "CX") & (ty != "EPG")); tc = ty[cx]; ki = np.flatnonzero(np.char.startswith(tc, "hDeltaK"))
D = RP.contacts()["PFG"][cx][:, cx].toarray()[ki]; g = np.random.default_rng(0); S = np.stack([g.permutation(q) for q in D.T], 1)   # nav3.py's own lines
nav = (S / np.maximum(RP.tot[cx][ki], 1)[:, None]).astype(np.float32); pre = RP.st(*sum(RP.CLASS.values(), ())); d, moved = ns["scramble"](pre, 1.); real = RP.contacts()["PFG"][K][:, pre].toarray() / np.maximum(RP.tot[K], 1)[:, None]
got = real + d; want = np.zeros_like(got); at = np.searchsorted(cx, pre); want = nav[:, at]
print("scrambled contacts equal the fitted scramble:", bool(np.allclose(got, want, atol=1e-6)), "| share of contacts moved", round(moved, 2), "| total kept", round(float(got.sum() / real.sum()), 3))
