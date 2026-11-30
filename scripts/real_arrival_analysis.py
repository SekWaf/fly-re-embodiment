#!/usr/bin/env python3
"""How real flies arrive at a food patch: Corrales-Carvajal, Faisal & Ribeiro 2016 eLife 5:e19920,
public head and body tracks (Dryad doi:10.5061/dryad.s58qh; downloaded 2026-11-29 with the
owner's approval). Canton S females alone in a 66 mm arena with 9 sucrose and 9 yeast patches of
radius 1.5 mm (180 g/L); 50 frames/s; 0.155 mm per pixel.

For every entry of the HEAD into 3 mm of a patch centre (the paper's "encounter"), it finds
whether the fly stops within the next 3 s while the head stays within 3 mm, and records where
the head is when the body first stops (speed below STOP_MM_S, smoothed over SMOOTH_S), and the
body speed before and after. Output: runs/real-arrival/summary.json and a figure.

    uv run --frozen python -I scripts/real_arrival_analysis.py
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
ENCOUNTER_MM = 3.0
SMOOTH_S = 0.1  # 5 frames: removes pixel jitter, keeps stepping-scale changes
STOP_MM_S = 0.5  # "stopped": body speed below this (the paper's rest class is < 0.2 mm/s)
WINDOW_S = 3.0
SUCROSE, YEAST = 2, 1


def smooth(a: np.ndarray, n: int) -> np.ndarray:
    k = np.ones(n) / n
    return np.convolve(np.nan_to_num(a), k, mode="same")


def fly_info(i: int):
    t = pd.read_csv(DATA / f"CANS_Info_fly_{i:03d}.csv", sep=";", header=None, skiprows=1)
    patches = t[[7, 8, 9]].dropna().to_numpy(float)  # substrate type, x px, y px
    condition = None
    return patches, condition


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cols = {}
    for name in ("HeadX", "HeadY", "BodyX", "BodyY"):
        cols[name] = pd.read_csv(
            DATA / f"CANS_{name}Centroids.csv", sep=";", dtype=np.float32, engine="c"
        ).to_numpy()
    n_flies = cols["HeadX"].shape[1]
    n = round(SMOOTH_S * FPS)
    events = []
    for f in range(n_flies):
        patches, _ = fly_info(f + 1)
        hx, hy = cols["HeadX"][:, f] * PX_MM, cols["HeadY"][:, f] * PX_MM
        bx, by = cols["BodyX"][:, f] * PX_MM, cols["BodyY"][:, f] * PX_MM
        ok = np.isfinite(hx) & np.isfinite(bx)
        last = np.flatnonzero(ok)
        if not len(last):
            continue
        end = last[-1] + 1
        hx, hy, bx, by = hx[:end], hy[:end], bx[:end], by[:end]
        bxs, bys = smooth(bx, n), smooth(by, n)
        v = np.r_[0.0, np.hypot(np.diff(bxs), np.diff(bys)) * FPS]
        for kind, px, py in patches:
            if kind not in (SUCROSE, YEAST):
                continue
            cx, cy = px * PX_MM, py * PX_MM
            dh = np.hypot(hx - cx, hy - cy)
            db = np.hypot(bx - cx, by - cy)
            inside = dh < ENCOUNTER_MM
            entries = np.flatnonzero(inside[1:] & ~inside[:-1]) + 1
            for e in entries:
                if e < FPS or e + WINDOW_S * FPS >= end:
                    continue
                before = v[e - int(FPS) : e]
                if np.nanmedian(before) < 2.0:  # walking in (paper: walking > 2 mm/s)
                    continue
                w = slice(e, e + int(WINDOW_S * FPS))
                stopped = (v[w] < STOP_MM_S) & (dh[w] < ENCOUNTER_MM)
                k = np.flatnonzero(stopped)
                ev = {
                    "fly": f + 1,
                    "patch": "sucrose" if kind == SUCROSE else "yeast",
                    "speed_in_mm_s": float(np.nanmedian(before)),
                    "head_min_mm": float(np.nanmin(dh[w])),
                }
                if len(k):
                    s = e + k[0]
                    ev |= {
                        "stopped": True,
                        "stop_after_s": float(k[0] / FPS),
                        "head_at_stop_mm": float(dh[s]),
                        "body_at_stop_mm": float(db[s]),
                        # speed profile around the stop, -0.6..+0.4 s
                        "profile": [float(x) for x in v[s - 30 : s + 21 : 5]],
                        "head_profile": [float(x) for x in dh[s - 30 : s + 21 : 5]],
                    }
                else:
                    ev["stopped"] = False
                events.append(ev)
    summary = {"patch_radius_mm": PATCH_R_MM, "events": len(events)}
    for kind in ("sucrose", "yeast"):
        ev = [e for e in events if e["patch"] == kind]
        st = [e for e in ev if e["stopped"]]
        head = np.array([e["head_at_stop_mm"] for e in st])
        summary[kind] = {
            "encounters_walking_in": len(ev),
            "stopped_within_3s": len(st),
            "head_at_stop_mm_percentiles_10_25_50_75_90": np.percentile(head, [10, 25, 50, 75, 90])
            .round(2)
            .tolist()
            if len(head)
            else None,
            "share_head_inside_patch_at_stop": float(np.mean(head < PATCH_R_MM))
            if len(head)
            else None,
            "share_head_within_0.5mm_outside_edge": float(np.mean(head < PATCH_R_MM + 0.5))
            if len(head)
            else None,
            "stop_after_entry_s_median": float(np.median([e["stop_after_s"] for e in st]))
            if st
            else None,
            "mean_speed_profile_minus0.6_to_plus0.4s": np.nanmean(
                [e["profile"] for e in st if len(e["profile"]) == 11], axis=0
            )
            .round(2)
            .tolist()
            if st
            else None,
            "mean_head_distance_profile": np.nanmean(
                [e["head_profile"] for e in st if len(e["head_profile"]) == 11], axis=0
            )
            .round(2)
            .tolist()
            if st
            else None,
            "passes_head_min_mm_median": float(
                np.median([e["head_min_mm"] for e in ev if not e["stopped"]])
            )
            if len(ev) > len(st)
            else None,
        }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1), "utf-8")
    (OUT / "events.json").write_text(json.dumps(events), "utf-8")
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
