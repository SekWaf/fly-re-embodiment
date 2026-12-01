#!/usr/bin/env python3
"""Was the mouth really on the sugar at each counted meal? For every meal onset in the given run
folders: the labellum tip's distance from the sugar centre and height above the ground, the head
centre's distance, and whether the tip was inside the sugar patch (and within 0.06 mm of the
ground) at any point during the first 0.4 s of the meal. A brief touch can pass this diagnostic.

    uv run --frozen python -I scripts/meal_mouth_audit.py "find-food-confirm2/*"
"""

import json
import sys
from pathlib import Path

TOUCH_H = 0.06  # touching: labellum tip point within 0.06 mm of the floor (lowest vertex at it)
for pat in sys.argv[1:]:
    real = proxy = 0
    lines = []
    for f in sorted(Path("runs").glob(pat)):
        t = f / "trace.jsonl"
        if not t.exists():
            continue
        prev = None
        rows = [json.loads(x) for x in t.open()]
        for i, r in enumerate(rows):
            if (
                r.get("eating")
                and prev is not None
                and not prev.get("eating")
                and r["distance_to_food_mm"] < 3
            ):
                radius = json.loads((f / "manifest.json").read_text())["config"].get(
                    "food_radius_mm", 0.8
                )
                meal = rows[i : i + 20]
                touch = [
                    m
                    for m in meal
                    if m.get("labellum_distance_mm", 99) <= radius
                    and m.get("labellum_height_mm", 0) <= TOUCH_H
                ]
                (
                    lines.append(
                        (
                            f.name,
                            r["input_time_s"],
                            r.get("labellum_distance_mm"),
                            r.get("labellum_height_mm"),
                            r.get("head_distance_mm"),
                            radius,
                            bool(touch),
                        )
                    )
                )
                if touch:
                    real += 1
                else:
                    proxy += 1
            prev = r
    print(
        pat,
        "onsets with any mouth contact in the next 0.4 s:",
        real,
        "| onsets without recorded mouth contact:",
        proxy,
    )
    for l in lines:
        print("  ", l)
