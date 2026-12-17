"""Step 5 of confirm-cause-PLAN.md: the brain walks; food ahead / behind / left / right; smell vs food undetectable until touched. 60 s; found = foot or mouth on the sugar.
Fixed trial table (written before any step-5 walk): draw k = 0..11 -> body, plume and wind seed 7000 + k; food 10 mm away at
  ahead +-15, behind 180 -+15, left 90 +-15, right -90 -+15 deg from the starting heading (sign alternates with k: odd k = first value).
Compass (owner-approved separate compass model, 2026-11-28): every 20 ms the compass cells are held at a 50 Hz peak at the body's current heading (same peak as the held-still tests).
Body: the corrected turn decoder (legs.CalibratedEffectors, step 1a PASS). Arms: smell = 'active', undetectable = 'blind' (taste still works on touch).
usage: s5_walk.py LABEL BRAINFILE_PATTERN SEEDS SIDES [DRAWS]   e.g. s5_walk.py rep runs/brain-audit/out/W{}.pt 41,42 behind 0-11
Writes out/s5/LABEL-SEED-SIDE-DRAW-ARM.json (summary only). Resumable."""
import json, math, sys, time, traceback, psutil, multiprocessing as mp
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
from common import *
LANES = 6; WINDOWS = int(os.environ.get("S5_WINDOWS", 3000)); FOLDER = OUT / "s5"
DEG = {"ahead": (15, -15), "behind": (165, -165), "left": (105, 75), "right": (-105, -75)}
def lane(pipe, curves):
    try:
        import sys as _s; _s.path.insert(0, str(HERE))
        from fly_reembodiment.brain.ratemodel import load_wiring
        from fly_reembodiment.rate_loop import Ports
        from fly_reembodiment.physics import FlyGymBody
        import walk
        from legs import CalibratedEffectors
        walk.Effectors = CalibratedEffectors   # the corrected decoder, nothing else changed
        base = Ports(load_wiring("left_orns+even"), 15.0); import copy
        jobs = pipe.recv(); eps, ctx, bodies = [], [], []
        for name, seed, deg, arm in jobs:
            c = FlyGymBody(seed=seed, render=False, proboscis=True, head_aim=True, anatomical_hinge=True, reflected_stride_curves=curves); ctx.append(c)
            p = copy.copy(base); p.reset(); b = c.__enter__(); bodies.append(b)
            eps.append(walk.episode(b, p, seed, deg, arm, distance=10., windows=WINDOWS, tilt=0.))
        pipe.send([(next(e), float(b.observe().yaw_rad)) for e, b in zip(eps, bodies)])
        full = np.full(len(base.typ), np.nan, np.float32); idx = pipe.recv()
        while True:
            msg = pipe.recv(); res = []
            for e, b, (r, c) in zip(eps, bodies, msg):
                full[idx] = r
                try: res.append((e.send((full, c)), float(b.observe().yaw_rad)))
                except StopIteration as s: res.append((s.value, 0.))
            pipe.send(res)
            if isinstance(res[0][0], dict): break
        for c in ctx: c.__exit__(None, None, None)
    except Exception: pipe.send(traceback.format_exc())
def get(pipe):
    r = pipe.recv()
    if isinstance(r, str): raise RuntimeError(r)
    return r
def summary(r):
    rows = r["rows"]; xy = np.array([v["xy"] for v in rows], float); d = np.linalg.norm(xy - np.array(r["target"]), axis=1)
    hit = [v["t"] for v in rows if v["feet"] or v["wet"] or v["wet_end"]]
    return dict(found=hit[0] if hit else None, closest=float(d.min()), end=float(d[-1]), target=list(map(float, r["target"])), xy=xy[::25].round(2).tolist(),
                yaw=[round(float(v["yaw"]), 3) for v in rows[::25]], dna02=[round(float(v["hz"].get("DNa02_left", 0) - v["hz"].get("DNa02_right", 0)), 1) for v in rows[::25]] if "hz" in rows[0] else None)
def run(label, pattern, seed, sides, draws, m, p, ph, epg):
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides
    from fly_reembodiment.rate_loop import Effectors
    sys.path.insert(0, str(HERE)); from transfer import groups
    FOLDER.mkdir(parents=True, exist_ok=True)
    jobs = [(f"{label}-{seed}-{side}-{k}-{arm}", 7000 + k, DEG[side][0] if k % 2 else DEG[side][1], arm) for side in sides for k in draws for arm in ("active", "blind")]
    jobs = [j for j in jobs if not (FOLDER / f"{j[0]}.json").exists()]
    if not jobs: return
    m.load_state_dict(torch.load(pattern.format(seed), map_location="cpu", weights_only=True))
    with FlyGymBody(render=False) as b: curves = fit_reflected_strides(b)
    idx = np.unique(np.concatenate([Effectors(p, json.loads(Path("runs/astra63/calibration.json").read_text())).idx, *groups(p).values()]))
    for start in range(0, len(jobs), 24):
        js = jobs[start:start + 24]; t0 = time.time(); ctx = mp.get_context("spawn"); pipes, procs = [], []
        share = [s for s in (js[i::LANES] for i in range(LANES)) if s]
        for s in share:
            a, b = ctx.Pipe(); pr = ctx.Process(target=lane, args=(b, curves), daemon=True); pr.start(); a.send(s); pipes.append(a); procs.append(pr)
        flat = [j for s in share for j in s]
        bump = lambda yaws: np.stack([50 * np.maximum(0, np.cos(ph - y)) for y in yaws], 1).astype(np.float32)
        FY = [fy for q in pipes for fy in get(q)]; F = [f for f, y in FY]
        net = Batch(m, p, len(flat), (epg, bump([y for f, y in FY]))); net.step(np.tile(p.frame()[:, None], (1, len(flat))), 80)
        [q.send(idx) for q in pipes]
        for k in range(WINDOWS):
            net.hold = (epg, bump([y for f, y in FY])); R = net.step(np.stack(F, 1)); c = [p.audit(R[:, i], F[i], .02) for i in range(len(flat))]; o = 0
            for q, s in zip(pipes, share): q.send([(R[idx, o + i], c[o + i]) for i in range(len(s))]); o += len(s)
            FY = [fy for q in pipes for fy in get(q)]; F = [f for f, y in FY]
            if k % 250 == 0: print(label, seed, "window", k, round(time.time() - t0), "s", flush=True)
        for (name, *_), r in zip(flat, F):
            sm = summary(r); sm.update(name=name, layout=r["layout"], arm=r["arm"]); (FOLDER / f"{name}.json").write_text(json.dumps(sm))
            print(name, "found", sm["found"], "closest", round(sm["closest"], 2), flush=True)
        for pr in procs: pr.join(20)
if __name__ == "__main__":
    label, pattern, seeds, sides = sys.argv[1:5]; dr = sys.argv[5] if len(sys.argv) > 5 else "0-11"; a, b = map(int, dr.split("-")); draws = list(range(a, b + 1))
    from h_compass import ph, epg
    m, p = build(4)
    for s in seeds.split(","): run(label, pattern, int(s), sides.split(","), draws, m, p, ph, epg)
