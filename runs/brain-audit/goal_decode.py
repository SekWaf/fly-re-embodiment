"""Asked for by the independent checker: (1) leave-one-trial-out: does the peak's place predict the walked direction relative to the wind better than the fly's habitual direction and than shuffled trials? Same trials and frames (chosen on green) for green, green minus red (dff_diff) and red.
(2) wind-shift trials: peak displacement per degree of wind shift against matched no-shift trials. usage: goal_decode.py DIR"""
import sys; D_ = sys.argv[1]; sys.argv = ["x", D_]
import math; from scipy import stats as st
src = open("runs/brain-audit/goal_dir.py").read(); exec(src[:src.index("FILES = {}; F = load(")]); FILES = {}
f = lambda t, a: np.ravel(getattr(t, a)).astype(float)
def prep(t, chan):
    ts, od, wp, sp = f(t, "calc_ts"), f(t, "odor"), f(t, "calc_windpos"), f(t, "calc_speed"); n = min(map(len, (ts, od, wp, sp))); ok = np.isfinite(ts[:n] + od[:n] + wp[:n] + sp[:n]); ts, od, wp, sp = (v[:n][ok] for v in (ts, od, wp, sp))
    g = np.asarray(t.dff_green, float)[:8]; tt = f(t, "dff_ts")[:g.shape[1]]; g = g[:, :len(tt)]; q = max(1, round(1 / np.median(np.diff(tt)))); g = sm(g, q); ip = lambda v: np.interp(tt, ts, v); O = ip((od > .5).astype(float)) > .5; pre = (tt > 4) & (tt < ts[od > .5][0])
    a = g.max(0) - np.take_along_axis(g, ((g.argmax(0) + 4) % 8)[None], 0)[0]; on = runs(a > a[pre].mean() + 2 * a[pre].std(), q); x = np.asarray(getattr(t, chan), float)[:8, :len(tt)]
    if not np.isfinite(x).all(): return None
    x = sm(x, q); return tt, q, E @ (x - x[:, pre].mean(1, keepdims=True)), E @ x, on, O, np.angle(ip(np.cos(np.radians(wp))) + 1j * ip(np.sin(np.radians(wp)))), ip(sp) > 1
def loo(T, H, s):                                 # mean cos(error) of predicting H from T, offset learned on the other trials
    d = np.exp(1j * (H - s * T)); c = d.sum(-1, keepdims=True) - d; return np.cos(H - s * T - np.angle(c)).mean(-1)
def test(P, n=10000):
    hab = np.mean([loo(0 * H, H, 1) for T, H in P]); d = {s: np.mean([loo(T, H, s) for T, H in P]) for s in (1, -1)}; s = max(d, key=d.get); Z = [np.stack([G.permutation(T) for _ in range(n)]) for T, H in P]
    nul = np.maximum(*[np.mean([loo(z, H[None], k) for z, (_, H) in zip(Z, P)], 0) for k in (1, -1)]); return float(d[s]), float(hab), float(nul.mean()), float((1 + (nul >= d[s]).sum()) / (n + 1))
ALL = {fn: np.atleast_1d(sio.loadmat(fn, squeeze_me=True, struct_as_record=False)["syncstruct"]) for fn in sorted(glob.glob(f"{D}/*62617*.mat"))}
for when in ("whole odor", "last 3 s of odor"):
    for chan in ("dff_green", "dff_diff", "dff_red"):
        P = []
        for fn, S in ALL.items():
            z = []
            for t in S:
                if trial(t, "dff_green", False) is None: continue
                r = prep(t, chan)
                if r is None: continue
                tt, q, V, _, on, O, H, S1 = r; w = on & O & S1; w &= (tt > tt[O][-1] - 3) if when != "whole odor" else True
                if w.sum() >= q: z.append((cm(np.angle(V[w])), cm(H[w])))
            if len(z) >= 5: P.append(tuple(np.array(z).T))
        a = test(P); print(when, chan, "flies", len(P), "trials", sum(len(x[0]) for x in P), "| predicts walking direction, mean cos(error):", round(a[0], 3), "| habitual direction:", round(a[1], 3), "| shuffled:", round(a[2], 3), "p", round(a[3], 4), flush=True)
        if chan == "dff_green":
            for nz in (35, 60, 90): c = [test([(H + G.uniform(0, 6.28) + G.normal(0, math.radians(nz), len(H)), H) for T, H in P], 300)[3] < .05 for _ in range(40)]; print("    made-up link, noise", nz, "deg: found in", np.mean(c))
rows = {}
for fn, S in ALL.items():
    if not hasattr(S[0], "shift"): continue
    T0 = [f(t, "calc_ts")[np.flatnonzero(np.abs(np.nan_to_num(f(t, "allo_pos"))) > 2)[0]] for t in S if np.size(t.shift) and abs(float(t.shift)) == 90 and (np.abs(np.nan_to_num(f(t, "allo_pos"))) > 2).any()]
    if not T0: continue
    t0 = float(np.nanmedian(T0))
    for t in S:
        if np.ndim(t.dff_green) != 2 or not np.size(t.shift) or float(t.shift) not in (0., 90., -90.) or not np.nansum(f(t, "odor")): continue
        try: r = prep(t, "dff_green")
        except Exception: continue
        if r is None: continue
        tt, q, V, _, on, O, H, _ = r; A, B = on & (tt > t0 - 3) & (tt < t0), on & (tt > t0 + 2) & (tt < t0 + 5)
        if A.sum() >= q and B.sum() >= q: rows.setdefault(os.path.basename(fn)[11:26], []).append((float(t.shift), float(np.degrees(np.angle(np.exp(1j * (cm(np.angle(V[B])) - cm(np.angle(V[A])))))))))
z = np.array([r for v in rows.values() for r in v]); sh, no = z[z[:, 0] != 0], z[z[:, 0] == 0]; g = sh[:, 1] / sh[:, 0]
print("wind shift: flies", len(rows), "shifted trials with a peak before and after", len(sh), "| peak moved per deg of shift:", g.mean().round(2), "SD", g.std(ddof=1).round(2), "95% CI", np.round(st.t.interval(.95, len(g) - 1, g.mean(), st.sem(g)), 2), "| size of movement: shifted", np.abs(sh[:, 1]).mean().round(1), "not shifted", np.abs(no[:, 1]).mean().round(1), "n", len(no), "|", sh.round().tolist())
