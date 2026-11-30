#!/usr/bin/env python3
"""How often do real flies that come near a food patch actually reach it? Corrales-Carvajal et al.
2016 tracks (see scripts/real_arrival_analysis.py). For every time the head comes within NEAR_MM
of a patch centre (from farther away), the share that brings the head over the patch (centre
distance <= patch radius) or within feeding reach (<= 2.5 mm, the dataset's feeding radius) within
30 s, by patch type and by the fly's state (protein-deprived "AA-" or not; mated or virgin).

    uv run --frozen python -I scripts/real_reach_rate.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = (
    Path.home()
    / ".cache/fly-reembodiment/data/corrales-carvajal-2016/unpacked"
    / "Fly tracking data from Corrales-Carvajal 2016"
)
OUT = Path("runs/real-arrival")
FPS, PX_MM = 50.0, 0.15539
PATCH_R_MM = 9.6529 * PX_MM
FEED_MM = 16.0882 * PX_MM
NEAR_MM = 4.0
WINDOW_S = 30.0


def main() -> int:
    hx = pd.read_csv(DATA / "CANS_HeadXCentroids.csv", sep=";", dtype=np.float32).to_numpy()
    hy = pd.read_csv(DATA / "CANS_HeadYCentroids.csv", sep=";", dtype=np.float32).to_numpy()
    rows = []
    for f in range(hx.shape[1]):
        info = pd.read_csv(
            DATA / f"CANS_Info_fly_{f + 1:03d}.csv", sep=";", header=None, skiprows=1
        )
        metabolic, mating = int(info.iloc[0, 4]), int(info.iloc[0, 5])
        patches = info[[7, 8, 9]].dropna().to_numpy(float)
        x, y = hx[:, f] * PX_MM, hy[:, f] * PX_MM
        ok = np.flatnonzero(np.isfinite(x))
        if not len(ok):
            continue
        end = ok[-1] + 1
        x, y = x[:end], y[:end]
        for kind, px, py in patches:
            if kind not in (1, 2):
                continue
            d = np.hypot(x - px * PX_MM, y - py * PX_MM)
            near = d < NEAR_MM
            starts = np.flatnonzero(near[1:] & ~near[:-1]) + 1
            for s in starts:
                w = d[s : s + int(WINDOW_S * FPS)]
                if len(w) < WINDOW_S * FPS or np.nanmin(d[max(0, s - 50) : s]) < PATCH_R_MM:
                    continue  # too close to the end, or just left the patch
                rows.append(
                    {
                        "fly": f + 1,
                        "patch": "sucrose" if kind == 2 else "yeast",
                        "metabolic": metabolic,
                        "mating": mating,
                        "over_patch": bool(np.nanmin(w) <= PATCH_R_MM),
                        "within_feeding_reach": bool(np.nanmin(w) <= FEED_MM),
                        "closest_mm": float(np.nanmin(w)),
                    }
                )
    t = pd.DataFrame(rows)
    out = {}
    for keys, g in t.groupby(["patch", "metabolic", "mating"]):
        out["/".join(map(str, keys))] = {
            "approaches": len(g),
            "flies": int(g.fly.nunique()),
            "share_head_over_patch_30s": round(float(g.over_patch.mean()), 3),
            "share_within_feeding_reach_30s": round(float(g.within_feeding_reach.mean()), 3),
        }
    for patch, g in t.groupby("patch"):
        out[patch] = {
            "approaches": len(g),
            "share_head_over_patch_30s": round(float(g.over_patch.mean()), 3),
            "share_within_feeding_reach_30s": round(float(g.within_feeding_reach.mean()), 3),
        }
    (OUT / "reach_rate.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
