"""Audit every arm before endpoint extraction; exploratory chapter only."""

from runtime import HERE, Ports, load_wiring

# isort: split
import csv
import hashlib
import json
import math
import sys

import numpy as np
from challenge import stats, stopped_meal
from inspect_walks import replay
from rapid import state
from score import audit, measure, require
from transfer import groups
from walk import ARM


def table(tag, tilt=13):
    root = HERE / "dev3" / tag
    h = json.loads((root / "held.json").read_text())
    require(h["walk_gate"], "gate")
    p = Ports(load_wiring("left_orns+even"), 15.0)
    pools = {k + "_" + s: idx for (k, s), idx in groups(p).items()}
    degrees = (60, -60, 11, 171)
    data = {}
    rows = []
    donors = (31, 32, 33, 34)
    for d in donors:
        label = tag + str(d)
        name = "dev3/" + label
        w = state(name)
        sha = hashlib.sha256(b"".join(w[k].numpy().tobytes() for k in sorted(w))).hexdigest()
        require(
            hashlib.sha256((HERE / (name + ".pt")).read_bytes()).hexdigest() == h["hashes"][str(d)],
            "changed after gate",
        )
        seed = 88200 + d
        init = None
        for deg in degrees:
            start = None
            for arm in ARM:
                path = root / "walk" / f"{label}-{seed}-8-{deg}-150-{tilt}-{arm}.json"
                trace = json.loads(path.read_text())
                require(
                    [trace[k] for k in ["model", "sha", "seed", "layout", "arm", "tilt"]]
                    == [name, sha, seed, deg, arm, tilt],
                    "identity",
                )
                init = init or trace["initial"]
                require(init == trace["initial"], "pose")
                totals = audit(trace, p, windows=150, distance=8)
                r = trace["rows"]
                start = start or r[0]["ambient"]
                require(start == r[0]["ambient"], "initial odor")
                require(trace["tilt"] == tilt, "nominal tilt")
                error = replay(p, trace, pools)
                endpoint = measure(trace, 8)
                positions = np.array([v["xy"] for v in r])
                dist = np.linalg.norm(positions - trace["target"], axis=1)
                yaw1 = math.degrees(
                    np.unwrap([init["yaw_rad"]] + [v["yaw"] for v in r[:50]])[-1] - init["yaw_rad"]
                )
                row = {
                    "donor": d,
                    "body": seed,
                    "deg": deg,
                    "tilt": tilt,
                    "arm": arm,
                    "initial_raw": float(np.mean(start)),
                    "initial_left": start[0],
                    "initial_right": start[1],
                    **totals,
                    "yaw1": yaw1,
                    **endpoint,
                    "closest": float(dist.min()),
                    "end": float(dist[-1]),
                    "feet": sum(bool(v["feet"]) for v in r),
                    "wet": sum(v["wet"] for v in r),
                    "orders": sum(v["applied"]["eat"] for v in r),
                    "pump_peak": max(v["pump_integral"] for v in r),
                    "min_tip_distance": min(v["mouth"][0] for v in r),
                    "min_tip_height": min(v["mouth"][1] for v in r),
                    "max_pitch_deg": max(math.degrees(v["applied"]["pitch"]) for v in r),
                    "max_extension": max(v["applied"]["extension"] for v in r),
                    "stopped": stopped_meal(trace),
                    "replay_error": error,
                    "sha": sha,
                }
                rows.append(row)
                data[d, deg, arm] = row
    keys = list(rows[0])[5:-1]
    summary = {}
    for label, angles in [
        ("all", degrees),
        ("side", (60, -60)),
        ("ahead", (11,)),
        ("behind", (171,)),
        ("left", (60,)),
        ("right", (-60,)),
    ]:

        def value(d, arm, k, angles=angles, label=label):
            return float(
                np.mean(
                    [
                        data[d, a, arm][k]
                        * (np.sign(a) if k in ("yaw", "yaw1") and label == "side" else 1)
                        for a in angles
                    ]
                )
            )

        arms = {a: {k: stats([value(d, a, k) for d in donors]) for k in keys} for a in ARM}
        gains = {
            a: {k: stats([value(d, "active", k) - value(d, a, k) for d in donors]) for k in keys}
            for a in ARM[1:]
        }
        summary[label] = {"arms": arms, "active_minus": gains}
        print(
            label,
            [
                (a, *[round(arms[a][k]["mean"], 3) for k in ("progress", "feet", "wet", "stopped")])
                for a in ARM
            ],
            flush=True,
        )
    with (root / f"body{tilt}.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (root / f"body{tilt}.json").write_text(json.dumps(summary, allow_nan=False))


if __name__ == "__main__":
    table(sys.argv[1], int(sys.argv[2]))
