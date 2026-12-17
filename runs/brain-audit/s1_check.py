"""Step 1a test on bodies that did not make the table (501-504): firing-rate orders through the corrected decoder.
Pass: 10-80 deg/s ordered comes out within 25%, both directions, at walking orders 6 and 12 Hz (mean over 4 bodies)."""
import json
from common import *
from multiprocessing import Pool
def one(a):
    seed, w = a
    from fly_reembodiment.brain.ratemodel import load_wiring
    from fly_reembodiment.rate_loop import Ports
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides
    from legs import CalibratedEffectors
    p = Ports(load_wiring("left_orns+even"), 15.0); cal = json.loads(Path("runs/astra63/calibration.json").read_text()); out = []
    with FlyGymBody(render=False) as b: curves = fit_reflected_strides(b)
    g = {(t, s): np.flatnonzero((p.typ == t) & (p.side == s)) for t in ("DNa01", "DNa02", "DNg97", "DNg100") for s in ("left", "right")}
    for ask in (0, 5, -5, 10, -10, 20, -20, 40, -40, 80, -80):
        r = np.zeros(len(p.typ), np.float32)
        for c in ("DNg97", "DNg100"):
            for s in ("left", "right"): r[g[c, s]] = w
        r[g["DNa02", "left"]] = 20 + ask / 8; r[g["DNa02", "right"]] = 20 - ask / 8
        eff = CalibratedEffectors(p, cal); drive = (0., 0.)
        with FlyGymBody(seed=seed, render=False, proboscis=True, head_aim=True, anatomical_hinge=True, reflected_stride_curves=curves) as body:
            yaw, xy = [], []
            for j in range(125):
                o = eff.decode(r, j * .02); body.advance(.02, drive); drive = o.drive; e = body.observe(); yaw.append(e.yaw_rad); xy.append(e.position_mm[:2])
        y = np.degrees(np.unwrap(yaw))
        out.append(dict(seed=seed, walk=w, asked=ask, yaw=float(y[-1] - y[24]) / 2, speed=float(np.linalg.norm(np.diff(np.array(xy)[25:], axis=0), axis=1).sum() / 2), fwd=eff.speed.forward))
    return out
if __name__ == "__main__":
    import pandas as pd
    with Pool(6) as p: d = pd.DataFrame(sum(p.map(one, [(s, w) for s in (501, 502, 503, 504) for w in (3, 6, 12)], chunksize=1), []))
    d.to_json(OUT / "s1_check.json", orient="records")
    t = d.groupby(["walk", "asked"]).agg(yaw=("yaw", "mean"), sd=("yaw", "std"), speed=("speed", "mean"), fwd=("fwd", "mean")).reset_index(); t["ratio"] = t.yaw / t.asked; print(t.round(2).to_string())
    q = t[(t.walk >= 6) & (t.asked.abs() >= 10)]; print("PASS" if ((q.ratio - 1).abs() <= .25).all() else "FAIL")
