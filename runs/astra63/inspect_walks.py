"""Audit saved development trajectories and summarize matched descriptive observations.

Use on the development fleet only; deliberately refuses confirmation files.
"""

from runtime import HERE, Ports, load_wiring

# isort: split
import json
import sys

import numpy as np
from challenge import stopped_meal
from road import stats
from score import audit, measure, require
from transfer import groups

from fly_reembodiment.rate_loop import Effectors


def replay(p, trace, pools):
    """Reconstruct commands from logged per-side neural means, not sensory/world state."""
    effect = Effectors(p, json.loads((HERE / "calibration.json").read_text()))
    hz = np.full(len(p.typ), np.nan)
    worst = 0.0
    for row in trace["rows"]:
        for k, indices in pools.items():
            hz[indices] = row["hz"][k]
        require(np.isfinite(hz[effect.idx]).all(), "unlogged readout")
        out = effect.decode(hz, row["t"], cut_yaw=trace["arm"] == "no_yaw")
        command = row["pending"]
        require(out.eat == command["eat"], "neural pump replay")
        a = [*out.drive, out.pitch, out.extension, effect.pump.spikes, effect.turn.filtered]
        b = [
            *command["drive"],
            command["pitch"],
            command["extension"],
            row["pump_integral"],
            row["yaw_request"],
        ]
        worst = max(worst, float(np.max(np.abs(np.subtract(a, b)))))
    require(worst < 1e-4, "neural orders replay")
    return worst


def describe(p, file, pools):
    trace = json.loads(file.read_text())
    n = len(trace["rows"])
    a = trace["layout"]
    require(trace["seed"] == 81101, "not development")
    counts = audit(trace, p, windows=n, distance=6)
    replay_error = replay(p, trace, pools)
    meas = measure(trace, 6)
    r = trace["rows"]
    vals = stats(trace)
    s = np.sign(a)
    turn = np.rad2deg(np.unwrap([row["yaw"] for row in r]) - trace["initial"]["yaw_rad"]) * s
    pulses = [(round(row["t"], 2), row["wet_end"]) for row in r if row["meal"]]

    def avg(rows, f):
        return round(float(np.mean([f(x) for x in rows])), 3)

    chunks = []
    for j in range(0, n, 10):
        seg = r[j : j + 10]
        d = {
            k: avg(seg, lambda row, k=k: s * (row["hz"][k + "_left"] - row["hz"][k + "_right"]))
            for k in ("DNa02", "DNa01")
        }
        start = trace["initial"]["position_mm"][:2] if not j else r[j - 1]["xy"]
        v = np.linalg.norm(np.subtract(seg[-1]["xy"], start)) / (0.02 * len(seg))
        chunks.append(
            dict(
                t=seg[0]["t"],
                speed=round(v, 3),
                yaw=round(float(turn[j + len(seg) - 1]), 2),
                request=avg(seg, lambda row: s * row["yaw_request"]),
                orn=avg(seg, lambda row: row["input"]["orn_left"] + row["input"]["orn_right"]),
                mouth=avg(seg, lambda row: row["wet"]),
                pump=avg(seg, lambda row: row["pump_integral"]),
                **d,
            )
        )
    print(
        file.stem,
        *[
            round(float(vals[k]), 3)
            for k in ("orn", "wind", "yaw", "closest", "end", "foot", "mouth", "pump", "meal")
        ],
        round(float(turn.max()), 2),
        stopped_meal(trace),
        flush=True,
    )
    return {
        "counts": counts,
        "command_max_error": replay_error,
        "off_contact_pump": sum(row["applied"]["eat"] and not row["meal"] for row in r),
        "sha": trace["sha"],
        "metrics": vals | meas,
        "peak": float(turn.max()),
        "pulses": pulses,
        "stopped": stopped_meal(trace),
        "bins": chunks,
    }


if __name__ == "__main__":
    p = Ports(load_wiring("left_orns+even"), 15.0)
    pools = {k + "_" + s: idx for (k, s), idx in groups(p).items()}
    print("stem ORN JO yaw near end foot wet peakPump mealWindows maxSignedYaw stopped")
    for name in sys.argv[1:]:
        if name not in {"r3", "r7", "r8", "r10", "r11"}:
            raise ValueError(name)
        data = {
            f.stem: describe(p, f, pools)
            for f in sorted((HERE / "fleet").glob(name + "-81101-6-*.json"))
        }
        (HERE / (name + ".episodes.json")).write_text(json.dumps(data, allow_nan=False))
