"""Exploratory, added after goal_dir.py was seen: inside a trial, when the fly turns while the peak is on, how far does the peak move per degree of turning? 0 = stays put, +-1 = moves with the turn.
Change over 2 s windows (no overlap) in odor, only where heading changed by >= 30 deg. Per fly a least-squares slope; made-up peaks check the method. usage: goal_slope.py DIR"""
import sys; D_ = sys.argv[1]; sys.argv = ["x", D_]
src = open("runs/brain-audit/goal_dir.py").read(); exec(src[:src.index("FILES = {}; F = load(")]); FILES = {}
def pairs(t, chan):
    f = lambda a: np.ravel(getattr(t, a)).astype(float); im = getattr(t, chan)
    if trial(t, chan, False) is None: return []
    ts, od, wp = f("calc_ts"), f("odor"), f("calc_windpos"); n = min(len(ts), len(od), len(wp)); ok = np.isfinite(ts[:n] + od[:n] + wp[:n]); ts, od, wp = ts[:n][ok], od[:n][ok], wp[:n][ok]
    x = np.asarray(im, float)[:8]; tt = f("dff_ts")[:x.shape[1]]; q = max(1, round(1 / np.median(np.diff(tt)))); x = sm(x[:, :len(tt)], q); H = np.interp(tt, ts, np.unwrap(np.radians(wp))); O = np.interp(tt, ts, (od > .5).astype(float)) > .5; pre = (tt > 4) & (tt < ts[od > .5][0])
    a = x.max(0) - np.take_along_axis(x, ((x.argmax(0) + 4) % 8)[None], 0)[0]; on = runs(a > a[pre].mean() + 2 * a[pre].std(), q) & O; T = np.angle(E @ x); out = []; k = 0
    while k + 2 * q < len(tt):
        if on[k:k + 2 * q + 1].all(): out.append((H[k + 2 * q] - H[k], np.angle(np.exp(1j * (T[k + 2 * q] - T[k]))), T[k])); k += 2 * q
        else: k += 1
    return [o for o in out if math.radians(30) <= abs(o[0]) <= math.radians(150)]
import math
from scipy import stats as st
for chan in ("dff_green", "dff_red"):
    per = {}
    for f in sorted(glob.glob(f"{D}/*62617*.mat")):
        S = FILES.setdefault(f, np.atleast_1d(sio.loadmat(f, squeeze_me=True, struct_as_record=False)["syncstruct"])); z = [o for t in S for o in pairs(t, chan)]
        if len(z) >= 3: per[os.path.basename(f)[11:26]] = np.array(z)
    if len(per) < 4: print(chan, "too few flies", len(per)); continue
    sl = np.array([(z[:, 0] @ z[:, 1]) / (z[:, 0] @ z[:, 0]) for z in per.values()]); ci = st.t.interval(.95, len(sl) - 1, sl.mean(), st.sem(sl))
    print(chan, "flies", len(sl), "turns >= 30 deg", sum(map(len, per.values())), "slope mean", sl.mean().round(2), "SD", sl.std(ddof=1).round(2), "95% CI", np.round(ci, 2), "per fly", sl.round(2).tolist(), "median |peak change| deg", round(float(np.degrees(np.median(np.abs(np.concatenate([z[:, 1] for z in per.values()])))))), "median |turn| deg", round(float(np.degrees(np.median(np.abs(np.concatenate([z[:, 0] for z in per.values()])))))))
    for s in (0, 1, -1):
        mk = [np.angle(np.exp(1j * (s * z[:, 0] + G.normal(0, .5, len(z))))) for z in per.values()]; v = np.array([(z[:, 0] @ y) / (z[:, 0] @ z[:, 0]) for z, y in zip(per.values(), mk)]); print("   made-up slope", s, "-> measured", v.mean().round(2), "SD", v.std(ddof=1).round(2))
