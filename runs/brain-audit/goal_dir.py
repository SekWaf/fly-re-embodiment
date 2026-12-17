"""docs/tracks/goal-direction-PLAN.md: where the goal peak points in real flies (Kathman 2026 imaging). usage: goal_dir.py DIR [PATTERN]"""
import sys, glob, os, json, numpy as np, scipy.io as sio
D = sys.argv[1]; PAT = sys.argv[2] if len(sys.argv) > 2 else "62617"; G = np.random.default_rng(0); ph = np.arange(8) * 2 * np.pi / 8; E = np.exp(1j * ph)
sm = lambda x, n: np.apply_along_axis(lambda v: np.convolve(v, np.ones(n), "same") / np.convolve(np.ones(len(v)), np.ones(n), "same"), -1, x)
R = lambda a: abs(np.mean(np.exp(1j * np.asarray(a))))
cm = lambda a: np.angle(np.mean(np.exp(1j * np.asarray(a))))
def runs(b, n):                                   # keep only stretches of at least n samples
    o = np.zeros(len(b), bool); i = 0
    while i < len(b):
        j = i
        while j < len(b) and b[j]: j += 1
        if j - i >= n: o[i:j] = True
        i = max(j, i + 1)
    return o
def trial(t, chan, base):
    f = lambda a: np.ravel(getattr(t, a)).astype(float); im = getattr(t, chan)
    if np.ndim(im) != 2 or not t.closed_loop or (np.size(getattr(t, "shift", 0)) and np.any(np.nan_to_num(np.ravel(getattr(t, "shift", 0)).astype(float)) != 0)): return None
    if np.size(t.plume_valve) and np.any(np.nan_to_num(f("plume_valve"))): return None
    ts, od, wd, wp, sp = f("calc_ts"), f("odor"), f("wind"), f("calc_windpos"), f("calc_speed"); n = min(map(len, (ts, od, wd, wp, sp))); ok = np.isfinite(ts[:n] + od[:n] + wd[:n] + wp[:n] + sp[:n]); ts, od, wd, wp, sp = (v[:n][ok] for v in (ts, od, wd, wp, sp))
    if len(ts) < 500: return None
    o = od > .5; ons = np.flatnonzero(np.diff(o.astype(int)) == 1)
    if not 1 <= len(ons) <= 2 or not (wd[o] > .5).mean() > .9: return None
    x = np.asarray(im, float)[:8]; tt = f("dff_ts")[:x.shape[1]]; x = x[:, :len(tt)]
    if not np.isfinite(x).all() or len(tt) < 40: return None
    q = max(1, round(1 / np.median(np.diff(tt)))); x = sm(x, q); ip = lambda v: np.interp(tt, ts, v)
    H = np.angle(ip(np.cos(np.radians(wp))) + 1j * ip(np.sin(np.radians(wp)))); S = ip(sm(sp[None], 50)[0]); O = ip(o.astype(float)) > .5; pre = (tt > 4) & (tt < ts[ons[0]]) ; pre &= ip(wd) > .5 if (pre & (ip(wd) > .5)).sum() > 3 * q else True
    if pre.sum() < 2 * q or O.sum() < 2 * q: return None
    amp = lambda y: y.max(0) - np.take_along_axis(y, ((y.argmax(0) + 4) % 8)[None], 0)[0]
    a = amp(x); on = runs(a > a[pre].mean() + 2 * a[pre].std(), q) & O; y = x - x[:, pre].mean(1, keepdims=True) if base else x; V = E @ y; w = on & (S > 1)
    r = np.nan
    if w.sum() > 2 * q: p, h = np.unwrap(np.angle(V[w])), np.unwrap(H[w]); r = np.corrcoef(p, h)[0, 1] if p.std() > 0 and h.std() > 0 else np.nan
    return dict(T=cm(np.angle(V[on])) if on.sum() >= q else np.nan, H=cm(H[w]) if w.sum() >= q else np.nan, steadyT=R(np.angle(V[on])) if on.any() else np.nan, steadyH=R(H[w]) if w.any() else np.nan, r=r, gain=a[O].mean() - a[pre].mean(), on=on.sum() / O.sum(), uw=np.cos(H[O]).mean(), uwpre=np.cos(H[pre]).mean())
def load(chan, base):
    F = {}
    for f in sorted(glob.glob(f"{D}/*{PAT}*.mat")):
        S = FILES.setdefault(f, np.atleast_1d(sio.loadmat(f, squeeze_me=True, struct_as_record=False)["syncstruct"])); q = [r for r in (trial(t, chan, base) for t in S) if r]
        if q: F[os.path.basename(f)[:26]] = q
    return F
def stats(P, n=10000):                           # P: list of (T, H) per fly
    W = np.mean([R(T) for T, H in P]); nullW = np.mean([abs(np.exp(1j * G.uniform(0, 2 * np.pi, (n, len(T)))).mean(1)) for T, H in P], 0)
    dd = lambda s, HH: np.mean([abs(np.exp(1j * (T[None] - s * h)).mean(1)) for (T, _), h in zip(P, HH)], 0)
    d = {s: float(dd(s, [H[None] for _, H in P])[0]) for s in (1, -1)}; HS = [np.stack([G.permutation(H) for _ in range(n)]) for _, H in P]; nullD = np.maximum(dd(1, HS), dd(-1, HS)); s = max(d, key=d.get)
    pw, pd = float((1 + (nullW >= W).sum()) / (n + 1)), float((1 + (nullD >= d[s]).sum()) / (n + 1))
    return dict(W=float(W), W_chance=float(nullW.mean()), pW=pw, D=d[s], D_other_sign=d[-s], sign=s, D_chance=float(nullD.mean()), pD=pd, result="D" if pd < .05 and d[s] > W else "W" if pw < .05 else "N")
def rayleigh(a): n = len(a); z = n * R(a) ** 2; return float(np.exp(-z) * (1 + (2 * z - z * z) / (4 * n)))
FILES = {}; F = load("dff_green", False); sel = lambda F: {k: (np.array([r["T"] for r in v if np.isfinite(r["T"] + r["H"])]), np.array([r["H"] for r in v if np.isfinite(r["T"] + r["H"])])) for k, v in F.items()}
P = {k: p for k, p in sel(F).items() if len(p[0]) >= 5}; A = [r for v in F.values() for r in v]; print("flies", len(F), "trials", len(A), "| flies with >= 5 usable", len(P), "trials", sum(len(p[0]) for p in P.values()), flush=True)
print("MADE-UP PEAKS on the real trials: share called W / D / N (40 tries)")
for noise in (35, 60):
    for kind in "WDN":
        c = []
        for _ in range(40):
            Q = []
            for T, H in P.values(): u = G.uniform(0, 2 * np.pi); e = G.normal(0, np.radians(noise), len(H)); Q.append(((u + e) if kind == "W" else (u + H + e) if kind == "D" else G.uniform(0, 2 * np.pi, len(H)), H))
            c.append(stats(Q, 400)["result"])
        print("  noise", noise, "planted", kind, {k: c.count(k) / 40 for k in "WDN"}, flush=True)
fm = lambda key: np.array([np.nanmean([r[key] for r in v]) for v in F.values() if np.isfinite([r[key] for r in v]).any()])
for k, lab in (("gain", "Q1 peak minus opposite, odor minus before (dF/F)"), ("r", "Q1 correlation peak place - heading"), ("steadyT", "steadiness of the peak inside a trial (0-1)"), ("steadyH", "steadiness of heading inside a trial"), ("on", "share of odor time with a peak")): v = fm(k); print(lab, "mean over flies", v.mean().round(3), "SD", v.std(ddof=1).round(3), "n", len(v), "flies above 0:", int((v > 0).sum()))
print("Q1 flies' mean |r|", np.mean([abs(np.nanmean([r["r"] for r in v])) for v in F.values() if np.isfinite([r["r"] for r in v]).any()]).round(3), "| upwind cos: before", fm("uwpre").mean().round(3), "odor", fm("uw").mean().round(3))
out = {}
for name, chan, base in (("green", "dff_green", False), ("green minus own pre-odor level", "dff_green", True), ("red dye", "dff_red", False), ("red dye minus own pre-odor level", "dff_red", True)):
    Fi = load(chan, base) if name != "green" else F; Pi = sel(Fi)
    if chan == "dff_red": G2 = sel(F); Pi = {k: p for k, p in Pi.items()}
    Pi = {k: p for k, p in Pi.items() if len(p[0]) >= 5}
    if len(Pi) < 4: print(name, "too few flies", len(Pi)); continue
    s = stats(list(Pi.values())); offW = [cm(T) for T, H in Pi.values()]; offD = [cm(T - s["sign"] * H) for T, H in Pi.values()]; s |= dict(flies=len(Pi), trials=sum(len(p[0]) for p in Pi.values()), common_zero_W_p=rayleigh(offW), common_zero_D_p=rayleigh(offD)); out[name] = s | dict(per_fly={k: dict(n=len(T), W=round(R(T), 2), D=round(R(T - s["sign"] * H), 2), off=round(float(np.degrees(cm(T)))), spreadH=round(R(H), 2)) for k, (T, H) in Pi.items()})
    print(name, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()}, flush=True)
for k, v in out["green"]["per_fly"].items(): print("  ", k, v, "| own level removed:", out.get("green minus own pre-odor level", {}).get("per_fly", {}).get(k))
json.dump(out, open(f"runs/brain-audit/out/goal_dir_{PAT}.json", "w"), indent=1)
