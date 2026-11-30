#!/usr/bin/env python3
"""What real flies do when they stop next to a sugar patch with the head just outside feeding
reach. Corrales-Carvajal et al. 2016 tracks (see scripts/real_arrival_analysis.py): 66 mm arena,
sucrose and yeast patches of radius 1.5 mm, 50 frames/s, feeding radius 2.5 mm (head centre to
patch centre, the dataset's own).

Our brain fly sometimes stops with a middle foot on sugar and the head centre 2.8-3.0 mm from the
patch centre, then stands for 25 s without eating. For every real stop (body speed, smoothed over
displacement over 0.2 s, so pixel jitter averages out) stays below 0.5 mm/s for at least
MIN_STOP_S, and that begins with the head 2.5-3.5 mm from a sucrose patch centre (no
feeding contact in the second before): how long the stop lasts, whether the head then comes within
feeding reach within 5 s and 30 s (and whether the body walked to get there, more than 0.5 mm, or
the head alone moved), or whether the fly left (head beyond 5 mm). Also the same for stops with
the head 1.5-2.5 mm away (already within reach) for comparison.

    uv run --frozen python -I scripts/real_stop_outside_reach.py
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
PATCH_R_MM = 9.6529 * PX_MM  # 1.50 mm
FEED_MM = 16.0882 * PX_MM  # 2.50 mm
SPAN = 5  # frames each side: speed from the displacement over 0.2 s
STOP_MM_S = 0.5
MIN_STOP_S = 1.0  # our fly stands for 25 s; brief pauses in walking are not stops
BANDS = {"outside_reach_2.5_3.5mm": (FEED_MM, 3.5), "within_reach_1.5_2.5mm": (PATCH_R_MM, FEED_MM)}
SUCROSE = 2


def main() -> int:
    read = lambda name: pd.read_csv(DATA / name, sep=";", dtype=np.float32).to_numpy()
    hx, hy = read("CANS_HeadXCentroids.csv"), read("CANS_HeadYCentroids.csv")
    bx, by = read("CANS_BodyXCentroids.csv"), read("CANS_BodyYCentroids.csv")
    events = {k: [] for k in BANDS}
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
        stopped = np.nan_to_num(v, nan=99.0) < STOP_MM_S
        onsets = np.flatnonzero(stopped[1:] & ~stopped[:-1]) + 1
        for kind, px, py in patches:
            if kind != SUCROSE:
                continue
            dh = np.hypot(u - px * PX_MM, w - py * PX_MM)
            for s in onsets:
                if s < FPS or s + 30 * FPS > end or not np.isfinite(dh[s]):
                    continue
                if np.nanmin(dh[s - int(FPS) : s]) <= FEED_MM:
                    continue  # was already feeding-close in the second before
                for band, (lo, hi) in BANDS.items():
                    if not lo < dh[s] <= hi:
                        continue
                    after = dh[s : s + int(30 * FPS)]
                    run = np.flatnonzero(~stopped[s:end])
                    stop_s = (run[0] if len(run) else end - s) / FPS
                    if stop_s < MIN_STOP_S:
                        continue
                    reach = np.flatnonzero(after <= FEED_MM)
                    left = np.flatnonzero(after > 5.0)
                    t_reach = reach[0] / FPS if len(reach) else None
                    t_left = left[0] / FPS if len(left) else None
                    moved = None
                    if t_reach is not None:
                        k = s + reach[0]
                        moved = float(np.hypot(x[k] - x[s], y[k] - y[s]))
                    events[band].append(
                        {
                            "fly": f + 1,
                            "head_mm": float(dh[s]),
                            "stop_s": float(stop_s),
                            "reach_s": t_reach,
                            "left_s": t_left,
                            "body_moved_mm_to_reach": moved,
                        }
                    )
    res = {}
    for band, ev in events.items():
        n = len(ev)
        if not n:
            res[band] = {"stops": 0}
            continue
        reach5 = [e for e in ev if e["reach_s"] is not None and e["reach_s"] <= 5]
        reach30 = [e for e in ev if e["reach_s"] is not None]
        left_first = [
            e
            for e in ev
            if e["left_s"] is not None and (e["reach_s"] is None or e["left_s"] < e["reach_s"])
        ]
        stop = np.array([e["stop_s"] for e in ev])
        res[band] = {
            "stops": n,
            "flies": len({e["fly"] for e in ev}),
            "stop_duration_s_percentiles_25_50_75_90": [
                round(float(q), 2) for q in np.percentile(stop, [25, 50, 75, 90])
            ],
            "min_stop_s": MIN_STOP_S,
            "share_stopped_longer_than_10s": round(float(np.mean(stop > 10)), 3),
            "share_stopped_longer_than_25s": round(float(np.mean(stop > 25)), 3),
            "share_reached_feeding_within_5s": round(len(reach5) / n, 3),
            "share_reached_feeding_within_30s": round(len(reach30) / n, 3),
            "share_left_beyond_5mm_before_reaching": round(len(left_first) / n, 3),
            "of_those_reaching_body_moved_mm_median": round(
                float(np.median([e["body_moved_mm_to_reach"] for e in reach30])), 2
            )
            if reach30
            else None,
            "reach_s_median": round(float(np.median([e["reach_s"] for e in reach30])), 2)
            if reach30
            else None,
        }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stop_outside_reach.json").write_text(json.dumps(res, indent=1), "utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
