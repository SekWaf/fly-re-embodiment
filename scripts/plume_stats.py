#!/usr/bin/env python3
"""Statistics of the food scene's odor plume (plume.PuffPlume, the settings every food test uses),
at fixed points, to compare with plumes measured in walking-fly arenas.

For points downwind of the source and to the side of the plume's centre line: share of time the
odor is above a threshold (intermittency), whiffs per second (onsets above the threshold), mean
whiff duration, mean concentration. No fly, no brain.

    uv run --frozen python -I scripts/plume_stats.py
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fly_reembodiment.plume import PuffPlume  # noqa: E402

DT, DURATION_S = 0.02, 120.0
DOWNWIND_MM = (2.0, 5.0, 10.0, 15.0)
SIDE_MM = (0.0, 1.0, 2.0, 4.0, 8.0)
THRESHOLDS = (0.01, 0.05)


def main() -> int:
    out = {}
    for seed in (1, 2, 3):
        plume = PuffPlume((0.0, 0.0), math.pi, seed=seed)  # wind blows toward -x
        plume.warm_up(3.0, DT)
        pts = [(-d, s) for d in DOWNWIND_MM for s in SIDE_MM]
        c = np.zeros((round(DURATION_S / DT), len(pts)))
        for k in range(c.shape[0]):
            plume.step(DT)
            c[k] = [plume.concentration((x, y, 0.0)) for x, y in pts]
        for j, (x, y) in enumerate(pts):
            key = f"{-x:g} mm downwind, {y:g} mm to the side"
            e = out.setdefault(key, {"mean": []} | {f">{t:g}": [] for t in THRESHOLDS})
            e["mean"].append(float(c[:, j].mean()))
            for t in THRESHOLDS:
                on = c[:, j] > t
                onsets = int(np.sum(on[1:] & ~on[:-1]))
                e[f">{t:g}"].append(
                    (float(on.mean()), onsets / DURATION_S, on.sum() * DT / max(1, onsets))
                )
    res = {}
    for key, e in out.items():
        r = {"mean_concentration": round(float(np.mean(e["mean"])), 3)}
        for t in THRESHOLDS:
            v = np.array(e[f">{t:g}"])
            r[f"above_{t:g}"] = {
                "share_of_time": round(float(v[:, 0].mean()), 3),
                "whiffs_per_s": round(float(v[:, 1].mean()), 2),
                "mean_whiff_s": round(float(v[:, 2].mean()), 3),
            }
        res[key] = r
    Path("runs/plume-stats").mkdir(parents=True, exist_ok=True)
    Path("runs/plume-stats/summary.json").write_text(json.dumps(res, indent=1), "utf-8")
    for key, r in res.items():
        a, b = r["above_0.01"], r["above_0.05"]
        print(
            f"{key:34s} mean {r['mean_concentration']:.3f} | >0.01: {a['share_of_time']:.2f} "
            f"of time, {a['whiffs_per_s']:.1f}/s, {a['mean_whiff_s']:.2f} s | >0.05: "
            f"{b['share_of_time']:.2f}, {b['whiffs_per_s']:.1f}/s, {b['mean_whiff_s']:.2f} s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
