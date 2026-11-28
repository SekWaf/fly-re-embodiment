#!/usr/bin/env python3
"""Score Eon-style food-scene runs: one row per run, none left out.

Reads the run folders named in queue logs (their {"event": "computing"} line) and
prints, per run: food side, turn-rule setting, whether the first food was eaten (and by
3 s), the closest distance to it (the scene's own distance_to_food_mm), the side the fly
ended on, seconds spent grooming, the dust left at the end, and left/right steering spikes.

    uv run --frozen python scripts/eon_scene_tally.py runs/eon-style/q5/*.log \\
        --json runs/eon-style/q5/tally.json
"""

import argparse
import json
from pathlib import Path


def run_folder(log: Path) -> Path | None:
    for line in log.read_text("utf-8", errors="replace").splitlines():
        if line.startswith("{") and '"computing"' in line:
            return Path(json.loads(line)["output"])
    return None


def score(folder: Path) -> dict:
    man = json.loads((folder / "manifest.json").read_text("utf-8"))
    config = man["config"]
    metrics = json.loads((folder / "metrics.json").read_text("utf-8"))
    rows = [json.loads(line) for line in (folder / "trace.jsonl").open(encoding="utf-8")]
    first = [r for r in rows if r.get("food_index", 0) == 0]
    dt = rows[1]["time_s"] - rows[0]["time_s"] if len(rows) > 1 else 0.02
    side = "left" if config["foods_mm"][0][1] > 0 else "right"
    end_y = rows[-1]["position_mm"][1]
    return {
        "run": folder.name,
        "seed": config.get("seed", 0),
        "food_side": side,
        "steer_scale_hz": config.get("steer_scale_hz"),
        "steer_tau_s": config.get("steer_tau_s"),
        "duration_s": config.get("max_duration_s"),
        "ate_first_food": any(e["food"] == 0 for e in metrics.get("found_events", [])),
        "ate_within_3s": any(
            e["food"] == 0 and e["time_s"] <= 3.0 for e in metrics.get("found_events", [])
        ),
        "dust_left_at_end": round(rows[-1].get("dust", 0.0), 2),
        "closest_mm": round(min(r["distance_to_food_mm"] for r in first), 2),
        "ended_on_food_side": (end_y > 0) == (side == "left"),
        "groom_s": round(dt * sum(r.get("behavior") == "groom" for r in rows), 2),
        "steering_spikes": metrics.get("steering_spikes"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", type=Path, nargs="+")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    table = []
    for log in sorted(args.logs):
        folder = run_folder(log)
        if folder is None or not (folder / "metrics.json").exists():
            print(f"{log.stem}: not finished")
            continue
        row = {"job": log.stem, **score(folder)}
        table.append(row)
        spikes = row["steering_spikes"] or {}
        print(
            f"{row['job']:<16} seed {row['seed']} food {row['food_side']:<5} "
            f"scale {row['steer_scale_hz']} tau {row['steer_tau_s']}  "
            f"{row['duration_s']:g} s  ate {'YES' if row['ate_first_food'] else 'no ':<3} "
            f"(by 3 s {'yes' if row['ate_within_3s'] else 'no '})  "
            f"closest {row['closest_mm']:5.2f} mm  "
            f"ended on food side {'yes' if row['ended_on_food_side'] else 'no '}  "
            f"groomed {row['groom_s']:.2f} s (dust left {row['dust_left_at_end']:.0%})  "
            f"spikes L/R {spikes.get('left')}/{spikes.get('right')}"
        )
    if args.json:
        args.json.write_text(json.dumps(table, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
