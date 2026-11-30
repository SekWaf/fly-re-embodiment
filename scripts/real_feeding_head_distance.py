#!/usr/bin/env python3
"""Where is a real fly's head when it stands still at a sugar patch (most likely feeding)?
Corrales-Carvajal et al. 2016 tracks (see scripts/real_arrival_analysis.py): sucrose patches of
radius 1.5 mm, 50 frames/s, head and body centroids tracked.

A "standing bout" = body speed (displacement over 0.2 s) below 0.2 mm/s (the paper's rest
class) for at least 2 s with the head centre within 3.5 mm of a sucrose patch centre. For each
bout: the median head-centre distance from the patch centre. Tells how far in front of the
tracked head centre a real mouth must reach to touch the sugar. Tracking jitter of a centroid is
about 0.1 mm (docs/tracks/sugar-stop-search-lit.md); the patch edge is 1.5 mm.

    uv run --frozen python -I scripts/real_feeding_head_distance.py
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
SPAN = 5
REST_MM_S = 0.2
MIN_S = 2.0
NEAR_MM = 3.5
SUCROSE = 2


def main() -> int:
    def read(name):
        return pd.read_csv(DATA / name, sep=";", dtype=np.float32).to_numpy()

    hx, hy = read("CANS_HeadXCentroids.csv"), read("CANS_HeadYCentroids.csv")
    bx, by = read("CANS_BodyXCentroids.csv"), read("CANS_BodyYCentroids.csv")
    bouts = []
    for f in range(hx.shape[1]):
        info = pd.read_csv(
            DATA / f"CANS_Info_fly_{f + 1:03d}.csv", sep=";", header=None, skiprows=1
        )
        patches = info[[7, 8, 9]].dropna().to_numpy(float)
        ok = np.flatnonzero(np.isfinite(bx[:, f]))
        if not len(ok):
            continue
        end = ok[-1] + 1
        x, y = bx[:end, f] * PX_MM, by[:end, f] * PX_MM
        u, w = hx[:end, f] * PX_MM, hy[:end, f] * PX_MM
        xp, yp = np.pad(x, SPAN, mode="edge"), np.pad(y, SPAN, mode="edge")
        v = (
            np.hypot(xp[2 * SPAN :] - xp[: -2 * SPAN], yp[2 * SPAN :] - yp[: -2 * SPAN])
            * FPS
            / (2 * SPAN)
        )
        rest = np.nan_to_num(v, nan=99.0) < REST_MM_S
        for kind, px, py in patches:
            if kind != SUCROSE:
                continue
            dh = np.hypot(u - px * PX_MM, w - py * PX_MM)
            db = np.hypot(x - px * PX_MM, y - py * PX_MM)
            near = rest & (dh < NEAR_MM)
            edges = np.flatnonzero(np.diff(np.concatenate([[0], near.astype(int), [0]])))
            for a, b in zip(edges[::2], edges[1::2], strict=True):
                if (b - a) / FPS >= MIN_S:
                    bouts.append(
                        {
                            "fly": f + 1,
                            "s": (b - a) / FPS,
                            "head_mm": float(np.nanmedian(dh[a:b])),
                            "body_mm": float(np.nanmedian(db[a:b])),
                        }
                    )
    head = np.array([b["head_mm"] for b in bouts])
    body = np.array([b["body_mm"] for b in bouts])
    long = head[np.array([b["s"] for b in bouts]) >= 10]
    res = {
        "standing_bouts": len(bouts),
        "flies": len({b["fly"] for b in bouts}),
        "head_mm_percentiles_10_25_50_75_90": np.round(
            np.percentile(head, [10, 25, 50, 75, 90]), 2
        ).tolist(),
        "body_mm_median": round(float(np.median(body)), 2),
        "share_head_inside_patch": round(float(np.mean(head <= PATCH_R_MM)), 3),
        "share_head_within_0.3mm_of_edge": round(float(np.mean(head <= PATCH_R_MM + 0.3)), 3),
        "share_head_within_0.5mm_of_edge": round(float(np.mean(head <= PATCH_R_MM + 0.5)), 3),
        "share_head_within_1mm_of_edge": round(float(np.mean(head <= PATCH_R_MM + 1.0)), 3),
        "bouts_10s_or_longer": len(long),
        "head_mm_median_bouts_10s_or_longer": round(float(np.median(long)), 2)
        if len(long)
        else None,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "feeding_head_distance.json").write_text(json.dumps(res, indent=1), "utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
