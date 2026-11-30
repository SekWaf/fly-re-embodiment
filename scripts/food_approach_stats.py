#!/usr/bin/env python3
"""Food approaches in finished food trials, measured as in the real flies (scripts/real_reach_rate.py,
Corrales-Carvajal et al. 2016 tracks: after the head comes within 4 mm of a patch centre from
farther away, 57% bring the head within feeding reach, 1 mm outside the patch edge, within 30 s).

Per trial, for the first food: when the head first came within 4 mm of its centre, whether the
head then came within feeding reach (patch radius + 1 mm) before the trial ended, the closest
approach, whether the fly ate, whether it stood still for the rest of the trial with a foot on
sugar but never ate ("stuck"), and the share of time in odor before and after the closest pass.

    uv run --frozen python -I scripts/food_approach_stats.py runs/find-food-confirm2 full8 1400 1415 1.5
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

NEAR_MM, REACH_OUTSIDE_MM = 4.0, 1.0


def trial(folder: Path, radius: float) -> dict:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
    first = [r for r in rows if r["food_index"] == 0]
    t = np.array([r["time_s"] for r in first])
    # head centre to food centre, as in the real tracks (antenna midpoint when not recorded)
    d = np.array([r.get("head_distance_mm", r["distance_to_food_mm"]) for r in first])
    measure = "head centre" if all("head_distance_mm" in r for r in first) else "antenna midpoint"
    odor = np.array([np.mean(r["odor"]) for r in first])
    p = np.array([r["position_mm"][:2] for r in first])
    ate = any(r.get("eating") for r in rows)
    near = np.flatnonzero(d < NEAR_MM)
    k = int(np.argmin(d))
    out = {
        "distance_measured_from": measure,
        "came_within_4mm_s": round(float(t[near[0]]), 2) if len(near) else None,
        "reached_feeding_reach": bool(len(near) and d[near[0] :].min() <= radius + REACH_OUTSIDE_MM),
        "closest_mm": round(float(d.min()), 2),
        "ate": ate,
        "odor_share_before_pass": round(float((odor[: k + 1] > 0.01).mean()), 2),
        "odor_share_after_pass": round(float((odor[k + 1 :] > 0.01).mean()), 2) if k + 1 < len(t) else None,
    }
    if not ate and len(t) > 100:
        last = p[-250:] if len(p) > 250 else p  # the last 5 s
        feet = [r.get("feet_on_food") for r in first[-250:]]
        out["stuck_on_sugar"] = bool(
            np.ptp(last[:, 0]) < 1.0 and np.ptp(last[:, 1]) < 1.0 and any(feet)
        )
    return out


def main(root: str, arm: str, lo: int, hi: int, radius: float) -> int:
    trials = {s: trial(Path(root) / f"{arm}{s}", radius) for s in range(lo, hi + 1)}
    approached = [v for v in trials.values() if v["came_within_4mm_s"] is not None]
    res = {
        "trials": len(trials),
        "head_came_within_4mm": len(approached),
        "of_those_reached_feeding_reach": sum(v["reached_feeding_reach"] for v in approached),
        "share_reached": round(
            sum(v["reached_feeding_reach"] for v in approached) / max(1, len(approached)), 2
        ),
        "real_flies_share_reached_30s": 0.57,
        "ate": sum(v["ate"] for v in trials.values()),
        "stuck_on_sugar_not_eating": sum(bool(v.get("stuck_on_sugar")) for v in trials.values()),
        "trials_detail": trials,
    }
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    raise SystemExit(main(a[0], a[1], int(a[2]), int(a[3]), float(a[4])))
