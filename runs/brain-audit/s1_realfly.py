"""Step 1b: the walking model fitted to real flies gives the orders, as DNa02 / walking-cell rates, through the corrected decoder, to our body in our arena. No brain.
Turn order = 4/s x (model heading - body heading), at most 160 deg/s; walking order from the model's speed. Fixed before the first run. usage: s1_realfly.py behind|front [N]"""
import json, math, sys
from common import *
from multiprocessing import Pool
CACHE = {}
def one(a):
    draw, side, smell = a; f = OUT / "s1b" / f"{side}-{draw}-{'smell' if smell else 'none'}.json"
    if f.exists(): return json.loads(f.read_text())
    from fly_reembodiment.brain.ratemodel import load_wiring
    from fly_reembodiment.rate_loop import Ports
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides
    from fly_reembodiment.feeding import LabellumTasteSense
    from fly_reembodiment.foraging import FOOT_GROUND_MM
    from fly_reembodiment.plume import WindNavigator
    from legs import CalibratedEffectors
    from walk import Field
    if not CACHE:
        CACHE["p"] = Ports(load_wiring("left_orns+even"), 15.0)
        with FlyGymBody(render=False) as b: CACHE["c"] = fit_reflected_strides(b)
    p = CACHE["p"]; cal = json.loads(Path("runs/astra63/calibration.json").read_text()); eff = CalibratedEffectors(p, cal)
    span, vmax = cal["speed_span_hz"], cal["native_forward_curve"]["speed_mm_s"][-1]
    g = {(t, s): np.flatnonzero((p.typ == t) & (p.side == s)) for t in ("DNa01", "DNa02", "DNg97", "DNg100") for s in ("left", "right")}
    deg = (15 if draw % 2 else -15) if side == "front" else (165 if draw % 2 else -165)
    sense = LabellumTasteSense(p.circuit["sugar_ids"], p.circuit["bitter_ids"], touch_height_mm=.06)
    with FlyGymBody(seed=520 + draw % 4, render=False, proboscis=True, head_aim=True, anatomical_hinge=True, reflected_stride_curves=CACHE["c"]) as body:
        o0 = body.observe(); field = Field(o0, 7000 + draw, deg, 10., 0.); nav = WindNavigator(0., seed=draw * 2 + 1)
        goal = o0.yaw_rad; drive = (0., 0.); xy, yaw, found = [], [], None
        for j in range(3000):
            o = body.observe(); odor, bearing = field.observe(o); ft = body.feet_mm()
            on = (np.linalg.norm(ft[:, :2] - field.target, axis=1) <= field.food.radius_mm) & (ft[:, 2] <= FOOT_GROUND_MM)
            if on.any() or sense.physical_contact(body, field.food)[0]: found = j * .02; break
            nav.upwind_rad = o.yaw_rad + bearing; goal += math.radians(nav.sample(float(np.mean(odor)) if smell else 0., o.yaw_rad))
            e = math.remainder(goal - o.yaw_rad, 2 * math.pi); goal = o.yaw_rad + e; ask = max(-160., min(160., 4 * math.degrees(e)))
            r = np.zeros(len(p.typ), np.float32); r[g["DNa02", "left"]] = 20 + ask / 8; r[g["DNa02", "right"]] = 20 - ask / 8
            for c in ("DNg97", "DNg100"):
                for s in ("left", "right"): r[g[c, s]] = min(1., nav.speed_mm_s / vmax) * span
            out = eff.decode(r, j * .02); body.advance(.02, drive); drive = out.drive
            xy.append([float(v) for v in o.position_mm[:2]]); yaw.append(float(o.yaw_rad))
    d = np.linalg.norm(np.array(xy) - field.target, axis=1)
    res = dict(draw=draw, side=side, smell=smell, deg=deg, found=found, closest=float(d.min()), end=float(d[-1]), target=field.target.tolist(), xy=xy[::5], yaw=yaw[::5])
    f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(res)); print(f.stem, found, round(float(d.min()), 1), flush=True); return res
if __name__ == "__main__":
    side = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 48
    with Pool(6) as pool: R = pool.map(one, [(k, side, s) for k in range(n) for s in (1, 0)], chunksize=1)
    sh = {s: np.array([r["found"] is not None for r in R if r["smell"] == s]) for s in (1, 0)}; b = np.arange(n) % 4
    print(side, "found with smell %d/%d, undetectable %d/%d" % (sh[1].sum(), n, sh[0].sum(), n), "within 12 s", [sum(r["found"] is not None and r["found"] <= 12 for r in R if r["smell"] == s) for s in (1, 0)],
          "per body, smell minus none", [round(float(sh[1][b == k].mean() - sh[0][b == k].mean()), 2) for k in range(4) if (b == k).any()])
    print("PASS" if sh[1].mean() - sh[0].mean() >= .2 else "FAIL")
