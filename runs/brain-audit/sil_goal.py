"""Part A of left-out-connections-PLAN.md: do real goal cells (FC2) lean from the fly's heading toward upwind while it smells food off the wind? Siliciano 2026, 6 flies. Reads only the HDF5 tables with h5py (no pickles). usage: sil_goal.py DATA_DIR"""
import sys, json, h5py, numpy as np
from scipy import stats
D = sys.argv[1]; rng = np.random.default_rng(1); W = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
def table(g):
    o = {}
    for k in range(9):
        if f"block{k}_items" not in g: break
        n = [x.decode() for x in g[f"block{k}_items"][:]]; v = g[f"block{k}_values"]
        if v.ndim == 2:
            v = v[:]; o.update({a: v[:, i] for i, a in enumerate(n)})
    return o
import pickle
class Stub:
    def __init__(self, *a, **k): pass
    def __setstate__(self, s): pass
class Safe(pickle.Unpickler):      # only plain numpy arrays are built; everything else becomes an empty stand-in, nothing in the file can run
    OK = {("numpy.core.multiarray", "_reconstruct"), ("numpy", "ndarray"), ("numpy", "dtype")}
    def find_class(self, m, n):
        if (m, n) in self.OK: return getattr(np._core.multiarray, n) if n == "_reconstruct" else getattr(np, n)
        return slice if (m, n) == ("builtins", "slice") else (lambda *a, **k: Stub()) if n == "_new_Index" else Stub
AUTH = "auth" in sys.argv[2:]      # deviation 1 (after the first look): the authors' own angles, offset taken over all walking in clean air outside the smell, not only before it
cm = lambda a: np.angle(np.mean(np.exp(1j * a))); R = lambda a: abs(np.mean(np.exp(1j * a)))
def lean(d, want):      # circular fit of d = lean * want, lean in -1..2
    g = np.linspace(-1, 2, 301); return g[np.argmax([np.mean(np.cos(d - b * want)) for b in g])]
res = {k: [] for k in ("lean", "early", "late", "planted_upwind", "planted_heading", "shift", "out_lean", "n_s", "entries")}
for f in range(1, 7):
    with h5py.File(f"{D}/f{f}/postprocessing.h5", "r") as h: b, p, raw, ix = table(h["ft2"]), table(h["pv2"]), table(h["ft"]), h["ix/block0_values"][:].ravel()
    t = p["seconds"]; n = len(t); dt = np.nanmedian(np.diff(t)); reg = sorted({k.split("_", 1)[1] for k in p if k[0].isdigit()}); ph = {}
    for r in reg:
        c = sorted((k for k in p if k.endswith("_" + r) and k[0].isdigit()), key=lambda k: int(k.split("_")[0])); X = np.stack([p[k] for k in c], 1); X = np.nan_to_num(X - np.nanmin(X, 0)); ph[r] = np.angle(X @ np.exp(1j * (2 * np.pi * np.arange(len(c)) / len(c) - np.pi))); 
    if AUTH:
        q = Safe(open(f"{D}/f{f}/phase_dict.pkl", "rb")).load(); mine = ph; ph = {r: np.asarray(q["phase_" + r], float).ravel()[:n] for r in ("eb", "fsb_upper")}; print("   authors' angles against mine: agreement", {r: round(float(abs(np.mean(np.exp(1j * (ph[r] - mine[r]))))), 2) for r in ph}, "lengths", {r: len(v) for r, v in ph.items()}, n)
    eb, fc = ph["eb"], ph[[r for r in reg if "upper" in r][0]]; head = W(b["ft_heading"]); od = b["mfc2_stpt"] > 0.01; first = int(np.argmax(od)); v = np.hypot(np.gradient(b["ft_posx"]), np.gradient(b["ft_posy"])) / dt; walk = v > 2
    # orientation of each structure's angle axis relative to heading: the sign whose difference is steadiest over 20 s windows
    win = int(20 / dt); st = lambda a, s, q: np.mean([R(a[i:i + win] - s * q[i:i + win]) for i in range(0, n - win, win)])
    se = max((1, -1), key=lambda s: st(eb, s, head)); sf = max((1, -1), key=lambda s: st(fc, s, eb)); pre = walk & (np.arange(n) < first); e_h = se * eb; f_h = se * sf * fc; d = W(f_h - e_h); ref = pre if not AUTH else walk & ~od; d = W(d - cm(d[ref]))
    off = W(e_h - head); print(f"fly {f}: {n * dt:.0f} s, smell from {t[first]:.0f} s, regions {reg}, EPG vs heading sign {se} steadiness {st(eb, se, head):.2f} (other sign {st(eb, -se, head):.2f}); FC2 vs EPG sign {sf} {st(fc, sf, eb):.2f} ({st(fc, -sf, eb):.2f}); pre-smell FC2-EPG spread R {R(d[pre]):.2f}, heading there {np.degrees(cm(head[pre])):.0f} deg R {R(head[pre]):.2f}", flush=True)
    edge = np.diff(np.r_[0, od.astype(int), 0]); on, of = np.flatnonzero(edge == 1), np.flatnonzero(edge == -1); since = np.full(n, 1e9)
    for a, z in zip(on, of): since[a:z] = (np.arange(a, z) - a) * dt
    hi = (np.abs(head) > np.pi / 4) & (np.abs(head) < 3 * np.pi / 4) & walk; S = od & hi; w = -head
    res["lean"].append(lean(d[S], w[S])); res["early"].append(lean(d[S & (since < 2)], w[S & (since < 2)])); L = S & (since >= 2); res["late"].append(lean(d[L], w[L]) if L.sum() > 20 else np.nan); res["n_s"].append(S.sum() * dt); res["entries"].append(len(on))
    res["planted_upwind"].append(lean(W(w[S] + rng.permutation(d[pre])[np.arange(S.sum()) % pre.sum()]), w[S])); res["planted_heading"].append(lean(rng.permutation(d[pre])[np.arange(S.sum()) % pre.sum()], w[S]))
    res["shift"].append([lean(W(np.roll(f_h, int(s / dt)) - e_h - cm(W(f_h - e_h)[ref]))[S], w[S]) for s in rng.uniform(60, 300, 40)])
    # published check: 5 s before a return, outside, FC2 leads toward the boundary (side = sign of the heading change that brings the fly back = side of the strip)
    x = b["ft_posx"]; o = []; vx = np.gradient(x); sx = np.sign(np.nanmean((vx * np.sin(head))[walk])); print("   heading sign against sideways position:", sx, "share of walking samples agreeing", round(float(np.mean(np.sign(vx[walk]) == sx * np.sign(np.sin(head[walk])))), 2))
    for a, z in zip(of[:-1], on[1:]):
        if (z - a) * dt > 4: i = np.arange(max(a, z - int(5 / dt)), z - int(1 / dt)); s = np.sign(x[z] - x[i]); o.append(np.nanmean(np.sin(d[i]) * s * (sx if AUTH else 1)))
    res["out_lean"].append(np.nanmean(o)); print("   lean", {k: round(float(np.mean(v[-1])), 2) for k, v in res.items()}, "chance 5-95%", np.percentile(res["shift"][-1], [5, 95]).round(2).tolist(), "returns", len(o), flush=True)
for k, v in res.items():
    a = np.array([np.mean(x) for x in v], float); a = a[np.isfinite(a)]; q = stats.t.interval(.95, len(a) - 1, a.mean(), stats.sem(a)); print(f"{k:16s} n {len(a)} mean {a.mean():.2f} SD {a.std(ddof=1):.2f} 95% {q[0]:.2f} to {q[1]:.2f}")
json.dump({k: np.array(v, float).tolist() for k, v in res.items()}, open("runs/brain-audit/out/sil_goal%s.json" % ("_auth" if AUTH else ""), "w"))
