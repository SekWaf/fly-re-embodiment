"""Plan part F: the published model fitted to real walking flies, as a point walker, in the same arena and starts.
Not a brain. 10 mm downwind of a 1.5 mm food spot; smell / no smell; 12 s and 60 s; stops when it touches the spot."""
import json, math, sys
sys.path.insert(0, "src")
import numpy as np
from pathlib import Path
from fly_reembodiment.plume import PuffPlume, WindNavigator
from multiprocessing import Pool
N = 1000; DT = .02; T = 3000
def run(job):
    ang, smell, seed, scale = job
    pl = PuffPlume((0., 10.), -math.pi / 2, seed=seed, wind_mm_s=150.); pl.warm_up(1.5, DT)
    h = math.pi / 2 + math.radians(ang); xy = np.zeros(2); nav = WindNavigator(pl.upwind_rad, seed=seed + 7, turn_base=0., turn_mod_off=0.); best = 10.; y1 = None
    for j in range(T):
        pl.step(DT); ant = xy + 1.0 * np.array([math.cos(h), math.sin(h)])
        nav.upwind_rad = pl.wind_from_rad
        c = pl.concentration(ant) * scale if smell else 0.
        h += math.radians(nav.sample(c, h)); xy = xy + nav.speed_mm_s * DT * np.array([math.cos(h), math.sin(h)])
        d = float(np.hypot(xy[0], xy[1] - 10)); best = min(best, d)
        if d <= 1.5: return (ang, smell, scale, (j + 1) * DT, best)
    return (ang, smell, scale, math.inf, best)
if __name__ == "__main__":
    jobs = [(a, s, 1000 + i, sc) for sc in (1.,) for a in (15, -15, 165, -165) for s in (1, 0) for i in range(N // 2)]
    with Pool(2) as p: r = p.map(run, jobs, chunksize=50)
    out = {}
    for sc in (1.,):
        for name, aa in (("front", (15, -15)), ("behind", (165, -165))):
            for s in (1, 0):
                t = np.array([x[3] for x in r if x[0] in aa and x[1] == s and x[2] == sc])
                out[f"{name} {'smell' if s else 'no smell'} x{sc:g}"] = dict(n=len(t), in12=float((t <= 12).mean()), in60=float(np.isfinite(t).mean()), median_s=float(np.median(t[np.isfinite(t)])))
    Path("runs/brain-audit/out/f_noturns.json").write_text(json.dumps(out, indent=1)); [print(k, v) for k, v in out.items()]
