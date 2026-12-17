"""Plan parts A, E, G: the same fly, start, wind and plume; only the starting heading differs (food in front / behind).
usage: e_walk.py BRAIN SEED ARMS HEADINGS PLUMES WINDOWS   e.g. T 31 smell,nosmell,nowind front,behind 1,2 600
arms: smell, nosmell (food there, taste works on touch), nowind, noise (sensory spikes drawn at random), cue (rear wind replaced by the side-wind pattern)"""
import json, math, sys, time, traceback, psutil, multiprocessing as mp
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
from common import *
LANES = 6; DEG = {"front": (15, -15), "behind": (165, -165)}; FOLDER = OUT / "walk"
def lane(pipe, curves):
    try:
        from fly_reembodiment.brain.ratemodel import load_wiring
        from fly_reembodiment.rate_loop import Ports
        from fly_reembodiment.physics import FlyGymBody
        from walk import episode
        base = Ports(load_wiring("left_orns+even"), 15.0); import copy
        jobs = pipe.recv(); eps, ctx = [], []
        for name, seed, deg, arm, n in jobs:
            c = FlyGymBody(seed=seed, render=False, proboscis=True, head_aim=True, anatomical_hinge=True, reflected_stride_curves=curves); ctx.append(c)
            p = copy.copy(base); p.reset()
            if arm == "cue":
                inner = p.frame
                def frame(smell=(0., 0.), bearing=None, *a, _f=inner, _d=deg, **k):
                    if bearing is not None:
                        b = math.remainder(bearing, 2 * math.pi)
                        if abs(b) > math.radians(100): bearing = math.copysign(math.radians(75), _d)
                    return _f(smell, bearing, *a, **k)
                p.frame = frame
            eps.append(episode(c.__enter__(), p, seed, deg, {"nosmell": "blind", "nowind": "no_wind", "turnsnosmell": "blind"}.get(arm, "active"), distance=10., windows=n, tilt=0.))
        pipe.send([next(e) for e in eps])
        full = np.full(len(base.typ), np.nan, np.float32); idx = pipe.recv()
        dn = [np.flatnonzero((base.typ == "DNa02") & (base.side == s)) for s in ("left", "right")]; add = []
        for name, seed, deg, arm, n in jobs:   # G4: same draws for a given seed and heading, whatever the arm
            g = np.random.default_rng(seed * 11 + deg); a = np.zeros(n)
            if arm.startswith("turns"):
                t = g.normal(.75, .17) * g.random()
                while t < n * .02:
                    k = int(t / .02); a[k:k + 10] += g.choice([-1, 1]) * max(0., g.normal(30, 10)) / 4 / .2; t += max(.2, g.normal(.75, .17))
            add.append(a)
        step = 0
        while True:
            msg = pipe.recv(); res = []
            for e, (r, c), a in zip(eps, msg, add):
                full[idx] = r; full[dn[0]] += a[min(step, len(a) - 1)] / 2; full[dn[1]] -= a[min(step, len(a) - 1)] / 2
                try: res.append(e.send((full, c)))
                except StopIteration as s: res.append(s.value)
            pipe.send(res); step += 1
            if isinstance(res[0], dict): break
        for c in ctx: c.__exit__(None, None, None)
    except Exception: pipe.send(traceback.format_exc())
def get(pipe):
    r = pipe.recv()
    if isinstance(r, str): raise RuntimeError(r)
    return r
def run(brain, seed, arms, heads, plumes, n, m=None, p=None, tag=""):
    """Plume/body seed 900 + 10*donor + draw. Returns nothing; writes one file per trial."""
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides
    from fly_reembodiment.rate_loop import Effectors
    from transfer import groups
    FOLDER.mkdir(parents=True, exist_ok=True)
    jobs = [(f"{brain}{seed}{tag}-{h}-{d}-{a}-p{k}-{n}", 900000 + 10 * seed + k, d, a, n) for k in plumes for a in arms for h in heads for d in DEG[h]]
    jobs = [j for j in jobs if not (FOLDER / f"{j[0]}.json").exists()]
    if not jobs: return
    if m is None: m, p = build(4)
    m.load_state_dict(weights(brain, seed))
    with FlyGymBody(render=False) as b: curves = fit_reflected_strides(b)
    idx = np.unique(np.concatenate([Effectors(p, json.loads(Path("runs/astra63/calibration.json").read_text())).idx, *groups(p).values()]))
    for start in range(0, len(jobs), 24):
        js = jobs[start:start + 24]; t0 = time.time(); ctx = mp.get_context("spawn"); pipes, procs, share = [], [], [js[i::LANES] for i in range(LANES)]
        share = [s for s in share if s]
        for s in share:
            a, b = ctx.Pipe(); pr = ctx.Process(target=lane, args=(b, curves), daemon=True); pr.start(); a.send(s); pipes.append(a); procs.append(pr)
        flat = [j for s in share for j in s]; rng = [np.random.default_rng(j[1] * 7 + j[2]) for j in flat]
        net = Batch(m, p, len(flat)); net.step(np.tile(p.frame()[:, None], (1, len(flat))), 80)
        F = [f for q in pipes for f in get(q)]; [q.send(idx) for q in pipes]
        for k in range(n):
            X = [rng[i].poisson(f * .02).astype(np.float32) / .02 if flat[i][3] == "noise" else f for i, f in enumerate(F)]
            R = net.step(np.stack(X, 1)); c = [p.audit(R[:, i], X[i], .02) for i in range(len(flat))]; o = 0
            for q, s in zip(pipes, share): q.send([(R[idx, o + i], c[o + i]) for i in range(len(s))]); o += len(s)
            F = [f for q in pipes for f in get(q)]
            if k % 100 == 0: print(brain, seed, "window", k, round(time.time() - t0), "s", flush=True)
        for (name, *_), r in zip(flat, F):
            (FOLDER / f"{name}.json").write_text(json.dumps(r, default=lambda x: x.tolist() if hasattr(x, "tolist") else float(x)))
            d = np.linalg.norm(np.array([v["xy"] for v in r["rows"]]) - r["target"], axis=1)
            print(name, "closest", round(d.min(), 2), "end", round(d[-1], 1), "touch", any(v["feet"] or v["wet"] for v in r["rows"]), "ate", any(v["meal"] for v in r["rows"]), flush=True)
        for pr in procs: pr.join(20)
if __name__ == "__main__":
    b, s, a, h, k, n = sys.argv[1:7]
    for seed in s.split(","): run(b, int(seed), a.split(","), h.split(","), [int(x) for x in k.split(",")], int(n))
