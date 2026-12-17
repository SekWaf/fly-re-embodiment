"""smell-wind-trace-PLAN.md: score the fixed table, then (observation only) list where smell x wind-side lives and what it brings to the turn cells. usage: sw_read.py Q31 Q32 Q33 Q34"""
import sys
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
LAB = sys.argv[1:]; w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").astype(str).to_numpy(); sd = w.side; tot = np.asarray(abs(w.W).sum(1)).ravel()
pf = lambda *q: np.isin(np.arange(len(ty)), [i for i, t in enumerate(ty) if any(t == x or t.startswith(x + "_") for x in q)])
st = lambda *q: np.array([t.startswith(q) for t in ty])
def load(l): z = np.load(OUT / f"sw_{l}.npz"); R = np.zeros((2, 3, len(ty), 56), np.float32); R[:, :, z["keep"]] = z["A"]; return R.reshape(2, 3, len(ty), 8, 7)
def con(y): return np.mean([(y[..., 2 * i] - y[..., 2 * i + 1]) / 2 for i in range(3)], 0)   # wind left minus wind right, halved, over 45/90/120
def swx(R, g, k=1):
    L, Q = g & (sd == "left"), g & (sd == "right"); lr = [R[s, k][L].mean(0) - R[s, k][Q].mean(0) for s in (0, 1)]; W_, WS = (float(con(v).mean()) for v in lr)
    per = con(lr[1] - lr[0]); return float((R[1, k][g] - R[0, k][g])[:, :, :6].mean()), W_, WS - W_, per
def amp(R, g, s, k=1): x = R[s, k][g][:, :, :6]; return float((x.max(1) - x.min(1)).mean())
D = {l: load(l) for l in LAB}; ok = {}
def row(name, f):
    v = [f(D[l]) for l in LAB]; ok[name] = sum(a for a, _ in v); print(f"{name:34s} {'MATCH' if ok[name] >= .75 * len(LAB) else 'NO   '} {ok[name]}/{len(LAB)}", [t for _, t in v], flush=True)
def wind(g): return lambda R: (lambda S, W_, X, p: (abs(W_) >= 1 and abs(X) < abs(W_) / 2, f"S {S:.1f} W {W_:.1f} X {X:.1f}"))(*swx(R, g))
def smell(g): return lambda R: (lambda S, W_, X, p: (S >= 1 and abs(X) < S / 2, f"S {S:.1f} W {W_:.1f} X {X:.1f}"))(*swx(R, g))
def ratio(g, lo, hi): return lambda R: (lambda a, b: (lo <= (b + 1e-6) / max(a, 1e-6) <= hi, f"{b / max(a, 1e-6):.2f} ({a:.1f} to {b:.1f} Hz)"))(amp(R, g, 0), amp(R, g, 1))
print("cells found:", {k: int(g.sum()) for k, g in dict(AD1b2=pf("LHAD1b2"), MBON12=pf("MBON12"), MBON13_14=pf("MBON13", "MBON14"), MBON15_19=pf("MBON15", "MBON15-like", "MBON16", "MBON17", "MBON17-like", "MBON18", "MBON19"), FB5AB=pf("FB5AB"), FB5V=pf("FB5V"), hDeltaK=st("hDeltaK"), PFG=st("PFG"), hDeltaC=st("hDeltaC")).items()})
row("1 PFNa wind", wind(pf("PFNa"))); row("1 PFNm+p wind", wind(st("PFNm", "PFNp"))); row("2 AD1b2 smell", smell(pf("LHAD1b2")))
row("3 MBON12 smell", smell(pf("MBON12"))); row("3 MBON13+14 smell", smell(pf("MBON13", "MBON14"))); row("3 MBON15-19 smell", smell(pf("MBON15", "MBON15-like", "MBON16", "MBON17", "MBON17-like", "MBON18", "MBON19")))
row("4 FB5AB smell", smell(pf("FB5AB"))); row("5 FB5V pushed down", lambda R: (lambda S, *_: (S <= -1, f"S {S:.1f} from {R[0, 1][pf('FB5V')][:, :, :6].mean():.1f}"))(*swx(R, pf("FB5V"))))
row("6 hDeltaK peak ratio", ratio(st("hDeltaK"), 1.1, 1.7)); row("6 PFG peak ratio", ratio(st("PFG"), 1.1, 1.7)); row("7 hDeltaC+K peak ratio", ratio(st("hDeltaC", "hDeltaK"), 1.1, 1.8))
def turn(R, k=1): a, b = swx(R, ty == "DNa02", k), swx(R, ty == "DNa01", k); return 4 * a[2] + b[2], 4 * a[1] + b[1]
row("8 turn cells", lambda R: (turn(R)[0] >= 8, "X %.1f deg/s, clean wind %.1f" % turn(R)))
# observation: types with the largest smell x wind-side signal, and the turn cells' inputs
T, ti = np.unique(ty, return_inverse=True); nL, nR = (np.bincount(ti[sd == s], minlength=len(T)) for s in ("left", "right")); good = (nL > 0) & (nR > 0) & (T != "")
def bytype(R, k=1):
    mean = lambda q, s: np.bincount(ti[sd == s], q[sd == s], minlength=len(T)) / np.maximum(nL if s == "left" else nR, 1)
    c = [con(R[s, k]).mean(1) for s in (0, 1)]; lr = [mean(q, "left") - mean(q, "right") for q in c]; s = (R[1, k] - R[0, k])[:, :, :6].mean((1, 2)); return np.bincount(ti, s, minlength=len(T)) / np.bincount(ti, minlength=len(T)), lr[0], lr[1] - lr[0]
B = np.stack([bytype(D[l]) for l in LAB]); Wm, Xm = np.median(abs(B[:, 1]), 0), np.median(abs(B[:, 2]), 0)
same = abs(np.sign(B[:, 2]).sum(0)) == len(LAB); print("types with |X| >= 2 Hz per brain", [(abs(b[2])[good] >= 2).sum() for b in B], "|W| >= 2", [(abs(b[1])[good] >= 2).sum() for b in B], "|S| >= 2", [(abs(b[0])[good] >= 2).sum() for b in B], "| |X| >= 2 and same sign in all brains:", int((good & same & (abs(B[:, 2]) >= 2).all(0)).sum()))
for i in np.argsort(-Xm * good)[:30]: print(f"   {T[i]:16s} X {np.round(B[:, 2, i], 1).tolist()} W {np.round(B[:, 1, i], 1).tolist()} S {np.round(B[:, 0, i], 1).tolist()}")
for name in ("DNa02", "DNa01", "PFL3"):
    tl, tr = np.flatnonzero((ty == name) & (sd == "left")), np.flatnonzero((ty == name) & (sd == "right")); print("inputs of", name, "(Hz of drive, left minus right; W clean, X smell x wind)"); Z = []
    for l in LAB:
        z = torch.load(OUT / (f"{l}.pt" if l[0] == "Q" else f"v6/{l}.pt"), map_location="cpu", weights_only=True); g, o = np.exp(z["log_gain"].numpy()[w.type_index]), np.exp(z["log_out"].numpy()[w.type_index]); row_ = lambda c: np.asarray((w.W[c].multiply((g[c] / tot[c])[:, None])).mean(0)).ravel() * o
        d = row_(tl) - row_(tr); cc = [con(D[l][s, 1]).mean(1) for s in (0, 1)]; Z.append([np.bincount(ti, d * cc[0], minlength=len(T)), np.bincount(ti, d * (cc[1] - cc[0]), minlength=len(T))])
    Z = np.array(Z); print("   total W", Z[:, 0].sum(1).round(2).tolist(), "X", Z[:, 1].sum(1).round(2).tolist(), "| sum of positive X", np.maximum(Z[:, 1], 0).sum(1).round(2).tolist(), "negative", np.minimum(Z[:, 1], 0).sum(1).round(2).tolist())
    for j, q in ((0, "W"), (1, "X")): print("   largest", q, [(T[i], Z[:, j, i].round(2).tolist()) for i in np.argsort(-np.median(abs(Z[:, j]), 0))[:8]])
