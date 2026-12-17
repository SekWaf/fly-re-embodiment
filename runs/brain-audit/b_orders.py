"""Plan part B: made-up orders into the decoder, real body. No brain."""
import json, math
from common import *
from multiprocessing import Pool
def one(seed):
    from fly_reembodiment.brain.ratemodel import load_wiring
    from fly_reembodiment.rate_loop import Effectors, Ports
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides
    p = Ports(load_wiring("left_orns+even"), 15.0); cal = json.loads(Path("runs/astra63/calibration.json").read_text())
    with FlyGymBody(render=False) as b: curves = fit_reflected_strides(b)
    g = {(t, s): np.flatnonzero((p.typ == t) & (p.side == s)) for t in ("DNa01", "DNa02", "DNg97", "DNg100") for s in ("left", "right")}
    tests = [("DNa02", d, w) for w in (0, 6, 12) for d in (0, 2, -2, 5, -5, 10, -10, 20, -20)] + [("DNa01", d, 6) for d in (20, -20)]
    out = []
    for t, d, w in tests:
        r = np.zeros(len(p.typ), np.float32)
        for c in ("DNg97", "DNg100"):
            for s in ("left", "right"): r[g[c, s]] = w
        r[g[t, "left"]] = 20 + d / 2; r[g[t, "right"]] = 20 - d / 2
        eff = Effectors(p, cal); drive = (0., 0.)
        with FlyGymBody(seed=seed, render=False, proboscis=True, head_aim=True, anatomical_hinge=True, reflected_stride_curves=curves) as body:
            yaw, xy = [], []
            for j in range(100):
                o = eff.decode(r, j * .02); body.advance(.02, drive); drive = o.drive; e = body.observe(); yaw.append(e.yaw_rad); xy.append(e.position_mm[:2])
        yaw = np.degrees(np.unwrap(yaw)); xy = np.array(xy); path = np.linalg.norm(np.diff(xy[50:], axis=0), axis=1).sum() / .98
        out.append(dict(seed=seed, cell=t, diff=d, walk=w, asked=(4 if t == "DNa02" else 1) * d, yaw=(yaw[-1] - yaw[49]) / 1.0, speed=float(path), upright=e.upright_cosine))
    return out
if __name__ == "__main__":
    with Pool(4) as pool: rows = sum(pool.map(one, [501, 502, 503, 504]), [])
    (OUT / "b_orders.json").write_text(json.dumps(rows, default=float))
    import pandas as pd; d = pd.DataFrame(rows); print(d.groupby(["cell", "walk", "diff"]).agg(asked=("asked", "first"), yaw=("yaw", "mean"), sd=("yaw", "std"), speed=("speed", "mean"), up=("upright", "min")).round(1).to_string())
