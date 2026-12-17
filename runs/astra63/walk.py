"""Headless closed loop. One coupled window latency. No paths to motor from geometry."""

import argparse
import json
import math
import time
from dataclasses import asdict

from runtime import HERE, build, checkpoint, restore

# isort: split
import numpy as np
from held import SEEDS, digest
from transfer import groups

from fly_reembodiment.feeding import LabellumTasteSense
from fly_reembodiment.foraging import FOOT_GROUND_MM, FoodPatch
from fly_reembodiment.leg_senses import encode_window
from fly_reembodiment.physics import FEET, FlyGymBody
from fly_reembodiment.plume import PuffPlume
from fly_reembodiment.rate_loop import DT, Effectors, Orders, Stream, meal
from fly_reembodiment.stride_geometry import fit_reflected_strides

ARM = ("active", "blind", "no_wind", "no_yaw", "no_taste")
LAYOUT = {"left": 90, "right": -90, "ahead": 0, "behind": 180}
WINDOWS = 400


def rotation(deg):
    c, s = math.cos(deg), math.sin(deg)
    return np.array([[c, -s], [s, c]])


class Field:
    """One canonical seeded puff field. Reflect the whole realization, not just its mean."""

    def __init__(self, obs, seed, layout, distance=12.0, tilt=0.0):
        self.origin = np.array(obs.position_mm[:2])
        angle = LAYOUT.get(layout, layout)
        change = rotation(math.radians(abs(angle) - 90))
        if angle < 0:
            change = np.diag([1, -1]) @ change
        self.transform = rotation(obs.yaw_rad) @ change
        self.plume = PuffPlume(
            (0.0, distance), -math.pi / 2 + math.radians(tilt), seed=seed * 100, wind_mm_s=150.0
        )
        self.plume.warm_up(1.5, DT)
        self.target = self.origin + self.transform @ np.array([0.0, distance])
        self.food = FoodPatch(*self.target, 1.5)

    def observe(self, obs):
        self.plume.step(DT)
        a = self.plume.wind_from_rad
        v = self.transform @ np.array([math.cos(a), math.sin(a)])
        odor = tuple(
            self.plume.concentration(self.transform.T @ (xy[:2] - self.origin))
            for xy in (obs.antenna_left_mm, obs.antenna_right_mm)
        )
        return odor, math.atan2(v[1], v[0]) - obs.yaw_rad


def trial(body, brain, seed, layout, arm, smoke=False, *, distance=12.0, windows=WINDOWS):
    brain.reset()
    if not smoke:
        brain.step(brain.ports.frame(), windows=20)
    loop = episode(body, brain.ports, seed, layout, arm, smoke, distance=distance, windows=windows)
    frame = next(loop)
    while True:
        feedback = brain.step(frame)
        try:
            frame = loop.send(feedback)
        except StopIteration as result:
            return result.value


def episode(body, p, seed, layout, arm, smoke=False, *, distance=12.0, windows=WINDOWS, tilt=0.0):
    """Yield actual receptor frames; consume returned full-brain rates and their audits."""
    eff = Effectors(p, json.loads((HERE / "calibration.json").read_text()))
    sensors = LabellumTasteSense(
        p.circuit["sugar_ids"], p.circuit["bitter_ids"], touch_height_mm=0.06
    )
    body.enable_leg_sampling()
    start = body.observe()
    field = Field(start, seed, layout, distance, tilt)
    record = groups(p)
    last = Orders()
    history = {}
    rows = []
    for j in range(4 if smoke else windows):
        obs = body.observe()
        odor, bearing = field.observe(obs)
        feet = body.feet_mm()
        on = (np.linalg.norm(feet[:, :2] - field.target, axis=1) <= field.food.radius_mm) & (
            feet[:, 2] <= FOOT_GROUND_MM
        )
        contact = [FEET[k] for k in np.flatnonzero(on)]
        wet, distance, height = sensors.physical_contact(body, field.food)
        legs, history = encode_window(p.legs, body.leg_samples(), history, enabled=True)
        frame = p.frame(
            (0.0, 0.0) if arm == "blind" or smoke else odor,
            None if arm == "no_wind" or smoke else bearing,
            () if arm == "no_taste" or smoke else contact,
            wet and arm != "no_taste" and not smoke,
            dynamic=True,
            leg_hz=legs,
        )
        rates, counts = yield frame
        future = eff.decode(rates, j * DT, cut_yaw=arm == "no_yaw")
        # The body never uses spikes from its own future.
        body.set_proboscis(last.extension)
        body.set_aim(0.0, last.pitch, 0.0)
        body.advance(DT, last.drive)
        end = body.observe()
        wet_end, d_end, h_end = sensors.physical_contact(body, field.food)
        rows.append(
            {
                "t": j * DT,
                "xy": end.position_mm[:2],
                "yaw": end.yaw_rad,
                "upright": end.upright_cosine,
                "ambient": odor,
                "bearing": bearing,
                "feet": contact,
                "wet": bool(wet),
                "wet_end": bool(wet_end),
                "mouth": [distance, height, d_end, h_end],
                "input": counts,
                "hz": {g + "_" + s: float(rates[i].mean()) for (g, s), i in record.items()},
                "applied": asdict(last),
                "pending": asdict(future),
                "pump_integral": float(eff.pump.spikes),
                "yaw_request": eff.turn.filtered,
                "meal": meal(last, wet, wet_end),
            }
        )
        last = future
    return {
        "seed": seed,
        "layout": layout,
        "arm": arm,
        "initial": asdict(start),
        "target": field.target.tolist(),
        "rows": rows,
    }


def run(args):
    start = time.perf_counter()
    if not args.smoke:
        if not args.experimental or args.variant is None:
            raise SystemExit("Require --experimental and a variant; see REPORT.md")
        gate = json.loads((HERE / args.variant / "held.json").read_text())
        if not gate["walk_gate"] or gate["variant"] != args.variant:
            raise SystemExit("Held-still gate not passed")
    m, p = build("cpu" if args.smoke else "cuda", 0 if args.smoke else 15.0)
    brain = Stream(m, p)
    with FlyGymBody(render=False) as b:
        curves = fit_reflected_strides(b)
    for s in SEEDS:
        variant = "v4" if args.smoke else args.variant
        fingerprint = digest(checkpoint(variant, s))
        if not args.smoke and gate["hashes"][str(s)] != fingerprint:
            raise ValueError("Checkpoint changed after held gate")
        restore(m, variant, s)
        for layout in LAYOUT:
            for arm in ARM:
                if not args.smoke and (HERE / "STOP").exists():
                    raise SystemExit("Paused between trials")
                seed = 714 if args.smoke else 76300 + s
                path = HERE / variant / "walk" / f"{seed}-{layout}-{arm}.json"
                if path.exists() and not args.smoke:
                    continue
                with FlyGymBody(
                    seed=seed,
                    render=False,
                    proboscis=True,
                    head_aim=True,
                    anatomical_hinge=True,
                    reflected_stride_curves=curves,
                ) as body:
                    result = trial(body, brain, seed, layout, arm, args.smoke)
                result.update(variant=variant, parent=s, sha256=fingerprint)
                if args.smoke:
                    print(
                        "CPU, clean air, wind/taste off, leg senses on, no scoring",
                        time.perf_counter() - start,
                    )
                    print(json.dumps(result["rows"][-1], allow_nan=False))
                    return
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(result, allow_nan=False))
                tmp.replace(path)
                print(path, "elapsed", time.perf_counter() - start, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", nargs="?", choices=("N", "B", "BF"))
    ap.add_argument("--experimental", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    run(ap.parse_args())
