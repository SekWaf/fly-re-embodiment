"""confirm-cause-PLAN.md step 1a: measured yaw rate for each leg-drive difference at each walking drive (no brain). Bodies 511-514 make the table; s1_check.py tests it on 501-504."""
import json, math, sys
from common import *
from multiprocessing import Pool
FWD = (.15, .25, .35, .43); DIF = (0, .1, .2, .3, .4, .5, .65, .8, 1.0, 1.3)
def pair(f, d, s):
    outer = max(f, min(1.5, d / 2)); inner = max(-1.5, outer - d); return (inner, outer) if s > 0 else (outer, inner)
def one(a):
    seed, f = a
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides
    with FlyGymBody(render=False) as b: curves = fit_reflected_strides(b)
    out = []
    for d in DIF:
        for s in (1, -1):
            if d == 0 and s < 0: continue
            with FlyGymBody(seed=seed, render=False, proboscis=True, head_aim=True, anatomical_hinge=True, reflected_stride_curves=curves) as body:
                yaw = []
                for j in range(125): body.advance(.02, pair(f, d, s)); yaw.append(body.observe().yaw_rad)
            y = np.degrees(np.unwrap(yaw)); out.append(dict(seed=seed, fwd=f, dif=d, sign=s, yaw=float(y[-1] - y[24]) / 2))
    return out
if __name__ == "__main__":
    with Pool(6) as p: rows = sum(p.map(one, [(s, f) for s in (511, 512, 513, 514) for f in FWD], chunksize=1), [])
    (OUT / "s1_table.json").write_text(json.dumps(rows))
    import pandas as pd; d = pd.DataFrame(rows); d["toward"] = d.yaw * d.sign; print(d.groupby(["fwd", "dif"]).toward.agg(["mean", "std", "count"]).unstack(0).round(1).to_string())
