"""Strict scorecard for the pre-registered walk, not a trajectory optimiser."""

import argparse
import json
import math

from runtime import HERE, Ports, checkpoint, load_wiring

# isort: split
import numpy as np
from held import SEEDS, beats, digest, summary
from walk import ARM, DT, LAYOUT, WINDOWS, Orders, asdict, rotation


def require(valid, label):
    if not valid:
        raise ValueError(f"INVALID: {label}")


def audit(trial, p, *, windows=WINDOWS, distance=12):
    arm = trial["arm"]
    rows = trial["rows"]
    require(len(rows) == windows, "incomplete trace")
    obs = trial["initial"]
    target = np.array(obs["position_mm"][:2]) + rotation(
        obs["yaw_rad"] + math.radians(LAYOUT.get(trial["layout"], trial["layout"]))
    ) @ [distance, 0]
    require(np.allclose(target, trial["target"], rtol=0, atol=1e-7), "target")
    if "tilt" in trial:
        audit_wind(trial, distance)
    previous = json.loads(json.dumps(asdict(Orders())))
    sums = {k: 0.0 for k in p.groups}
    p.reset()
    for j, r in enumerate(rows):
        require(
            r["t"] == j * DT and r["applied"] == previous and r["upright"] > 0,
            "timing, latency or posture",
        )
        previous = r["pending"]
        if arm == "no_yaw":
            require(previous["drive"][0] == previous["drive"][1], "yaw disconnection")
        if arm == "no_taste":
            mouth, feet = False, ()
        else:
            mouth, feet = r["wet"], r["feet"]
        want = p.frame(
            (0, 0) if arm == "blind" else r["ambient"],
            None if arm == "no_wind" else r["bearing"],
            feet,
            mouth,
            dynamic=True,
        )
        placement = np.zeros(len(p.typ), np.float32)
        placement[p.inputs] = want
        for k, ids in p.groups.items():
            count = r["input"][k]
            require(count >= 0 and math.isfinite(count), "input integral")
            sums[k] += count
            if not k.startswith("legs"):
                require(
                    math.isclose(
                        count,
                        float(placement[ids].sum(dtype=float)) * DT,
                        rel_tol=4e-5,
                        abs_tol=1e-6,
                    ),
                    k,
                )
    for side in ("left", "right"):
        require(sums["legs_" + side] > 0, "leg input")
        require((sums["C_" + side] + sums["E_" + side] > 0) == (arm != "no_wind"), "wind input")
    return sums


def audit_wind(trial, distance):
    # Tilt is the *nominal* direction. Reconstruct every crosswind draw as well.
    from fly_reembodiment.plume import PuffPlume

    tilt = math.radians(trial["tilt"])
    angle = trial["layout"]
    plume = PuffPlume(
        (0.0, distance), -math.pi / 2 + tilt, seed=trial["seed"] * 100, wind_mm_s=150.0
    )
    plume.warm_up(1.5, DT)
    yaw = initial = trial["initial"]["yaw_rad"]
    for row in trial["rows"]:
        plume.step(DT)
        deviation = math.atan2(plume.meander, plume.wind_mm_s)
        bearing = initial + math.radians(angle) + np.sign(angle) * (tilt + deviation) - yaw
        require(
            abs(math.remainder(row["bearing"] - bearing, 2 * math.pi)) < 1e-6,
            "wind including meander",
        )
        yaw = row["yaw"]


def measure(trial, distance=12):
    obs = trial["initial"]
    rows = trial["rows"]
    angles = np.unwrap([obs["yaw_rad"]] + [r["yaw"] for r in rows])
    y = math.degrees(angles[-1] - angles[0])
    progress = distance - float(np.linalg.norm(np.subtract(rows[-1]["xy"], trial["target"])))
    meals = 0
    for r in rows:
        d, h, de, he = r["mouth"]
        require(
            (d <= 1.5 and h <= 0.06) == r["wet"] and (de <= 1.5 and he <= 0.06) == r["wet_end"],
            "mouth geometry",
        )
        require((r["pump_integral"] >= 3) == r["pending"]["eat"], "pump threshold")
        require(r["meal"] == (r["wet"] and r["wet_end"] and r["applied"]["eat"]), "meal logic")
        meals += int(r["meal"])
    return {"yaw": y, "progress": progress, "meal": int(meals > 0), "windows": meals}


def report(trials, inputs, feeding):
    def by_arm(data):
        return {
            a: {
                l: {k: summary([data[s, l, a][k] for s in SEEDS]) for k in data[SEEDS[0], l, a]}
                for l in LAYOUT
            }
            for a in ARM
        }

    input_stats = by_arm(inputs)
    odor = {
        l + "_" + side: summary(
            [
                inputs[s, l, "active"]["orn_" + side] - inputs[s, l, "blind"]["orn_" + side]
                for s in SEEDS
            ]
        )
        for l in LAYOUT
        for side in ("left", "right")
    }
    require(all(map(beats, odor.values())), "odor exposure vs blind")
    metrics = {k: measure(v) for k, v in trials.items()}

    def avg(s, a, key):
        return np.mean([metrics[s, l, a][key] for l in LAYOUT])

    def difference(key, a):
        return summary([avg(s, "active", key) - (avg(s, a, key) if a else 0) for s in SEEDS])

    nav = {
        f"progress_minus_{a}": difference("progress", a)
        for a in (None, "blind", "no_wind", "no_yaw")
    }
    for l, sign in [("left", 1), ("right", -1)]:
        nav["toward_" + l] = summary([sign * metrics[s, l, "active"]["yaw"] for s in SEEDS])
    nav_pass = all(map(beats, nav.values()))
    gain = {a: difference("meal", a) for a in ARM if a != "active"}
    total = {a: sum(metrics[s, l, a]["meal"] for s in SEEDS for l in LAYOUT) for a in ARM}
    coverage = sum(avg(s, "active", "meal") > 0 for s in SEEDS)
    sides = all(any(metrics[s, l, "active"]["meal"] for s in SEEDS) for l in ("left", "right"))
    passed = bool(
        nav_pass
        and feeding
        and total["active"] >= 10
        and not total["no_taste"]
        and coverage >= 4
        and sides
        and all(map(beats, gain.values()))
    )
    return {
        "inputs": input_stats,
        "odor": odor,
        "metrics": by_arm(metrics),
        "nav": nav,
        "nav_pass": nav_pass,
        "held_feed": feeding,
        "meal_gains": gain,
        "meal_trials": total,
        "success": passed,
    }


def score(variant):
    base = HERE / variant
    gates = json.loads((base / "held.json").read_text())
    require(gates["walk_gate"] and gates["variant"] == variant, "gate")
    p = Ports(load_wiring("left_orns+even"), 15.0)
    trials, inputs = {}, {}
    for s in SEEDS:
        seed = 76300 + s
        pin = digest(checkpoint(variant, s))
        require(pin == gates["hashes"][str(s)], "checkpoint")
        initial = None
        for l in LAYOUT:
            for a in ARM:
                trial = json.loads((base / "walk" / f"{seed}-{l}-{a}.json").read_text())
                require(
                    [trial[k] for k in ("variant", "parent", "seed", "layout", "arm", "sha256")]
                    == [variant, s, seed, l, a, pin],
                    "identity",
                )
                initial = initial or trial["initial"]
                require(initial == trial["initial"], "start match")
                inputs[s, l, a] = audit(trial, p)
                trials[s, l, a] = trial
    result = report(trials, inputs, gates["feeding_gate"])
    (base / "score.json").write_text(json.dumps(result, indent=1, allow_nan=False))
    print({k: result[k] for k in ("nav_pass", "meal_trials", "success")})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=("N", "B", "BF"))
    score(ap.parse_args().variant)
