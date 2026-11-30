#!/usr/bin/env python3
"""Does the smell input keep the left/right difference near the food? Replay, no brain.

Takes the odor each antenna received in finished food trials (trace.jsonl "odor") and runs it
through three receptor encoders, then asks, by distance to the food, how big the left/right
difference in receptor rate is and how often the side with the higher rate is the side the food
is on:
- hill: the food test's current input (150 Hz x I / (I + 0.2); hand-made, no adaptation);
- orn: the measured receptor input of orn.py (DM1, the strongest vinegar receptor type, with its
  filter, divisive gain control and slow adaptation; default settings);
- capped: the hill input after the diagnostic odor_level_cap 0.2 (runs/find-food-diag).

    uv run --frozen python -I scripts/smell_contrast_replay.py runs/find-food-confirm/full81300 ...
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fly_reembodiment.orn import OrnDynamics, type_responses  # noqa: E402

BINS = ((0.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 99.0))
TABLE = Path("configs/circuits/orn_responses_acv_v783.json")


def hill(i: float) -> float:
    return 150.0 * i / (i + 0.2)


def replay(folder: Path) -> list[dict]:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
    dm1 = type_responses(json.loads(TABLE.read_text("utf-8")))["DM1"]
    orn = {s: OrnDynamics(np.array([dm1])) for s in ("L", "R")}
    out, prev = [], 0.0
    for r in rows:
        dt = r["time_s"] - prev
        prev = r["time_s"]
        left, right = r["odor"]
        o_l = max(0.0, 8.0 + float(orn["L"].step(left, dt)[0]))
        o_r = max(0.0, 8.0 + float(orn["R"].step(right, dt)[0]))
        mean = (left + right) / 2
        k = 0.2 / mean if mean > 0.2 else 1.0
        fx, fy = r["food_mm"]
        hx, hy = np.mean([r["antenna_left_mm"][:2], r["antenna_right_mm"][:2]], axis=0)
        bearing = math.atan2(fy - hy, fx - hx) - r["yaw_rad"]
        side = math.sin(bearing)  # > 0: food on the left
        out.append(
            {
                "d": r["distance_to_food_mm"],
                "odor": mean,
                "side": side,
                "hill": (hill(left), hill(right)),
                "orn": (o_l, o_r),
                "capped": (hill(left * k), hill(right * k)),
            }
        )
    return out


def main(folders: list[str]) -> int:
    samples = [s for f in folders for s in replay(Path(f))]
    res = {}
    for lo, hi in BINS:
        b = [s for s in samples if lo <= s["d"] < hi and s["odor"] > 0.01 and abs(s["side"]) > 0.2]
        entry = {"samples": len(b), "mean_odor": round(float(np.mean([s["odor"] for s in b])), 3)}
        for enc in ("hill", "orn", "capped"):
            diff = np.array([s[enc][0] - s[enc][1] for s in b])
            level = np.array([(s[enc][0] + s[enc][1]) / 2 for s in b])
            right_side = np.mean([np.sign(d) == np.sign(s["side"]) for d, s in zip(diff, b)])
            entry[enc] = {
                "mean_rate_hz": round(float(level.mean()), 1),
                "mean_abs_left_right_hz": round(float(np.abs(diff).mean()), 2),
                "higher_side_is_food_side": round(float(right_side), 3),
            }
        res[f"{lo:g}-{hi:g} mm"] = entry
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
