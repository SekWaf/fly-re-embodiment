#!/usr/bin/env python3
"""Closed-loop tests of the central-complex steering (runs/nav-flip, runs/nav-plume PLAN.md files).

    uv run --frozen python scripts/nav_loop_test.py run --test flip --arm sign_minus --seeds 340 341 \
        --calibration ".../runs/nav-cx-cal/summary.json" --output ".../runs/nav-flip/sign_minus"
    uv run --frozen python scripts/nav_loop_test.py judge --test flip --root ".../runs/nav-flip"

flip: one food behind the fly (+-143 degrees), smell gate forced open, 4 s; does the yaw error to the
upwind direction fall (sign -1 expected) or grow (sign +1)? Arms: sign_minus, sign_plus, pfl3off.
plume: configs/food_brain.toml with navigation = "plume", 10 s; arms: brain (current brain steering),
cx, cx_pfl3off.
"""

import argparse
import json
import math
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
FLIP_FOODS = ([[-8.0, 6.0]], [[-8.0, -6.0]])  # about +-143 degrees from the start heading
FLIP_S = 4.0
PLUME_S = 10.0


def make_config(test: str, arm: str, seed: int, cal: dict) -> dict:
    config = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    config.update(
        engine="fast",
        seed=seed,
        video=False,
        navigation="plume",
        brain_balance=True,
        ipsi_boost=1.4,
        drop_one_sided=True,
    )
    spec = {
        "goal_set": cal["chosen_goal_set"],
        "lean": cal["chosen_lean"],
        "gate": "always" if test == "flip" else "fb5ab",
        "gate_threshold_hz": 5.0,
    }
    if test == "flip":
        config.update(max_duration_s=FLIP_S)
        config["foods_mm"] = FLIP_FOODS[seed % 2]
        spec["sign"] = 1 if arm == "sign_plus" else -1
        if arm == "pfl3off":
            spec["silence_pfl3"] = True
        config["navigation_cx"] = spec
    else:
        config.update(max_duration_s=PLUME_S)
        if arm != "brain":
            if arm == "cx_pfl3off":
                spec["silence_pfl3"] = True
            config["navigation_cx"] = spec
    return config


def run(args) -> int:
    from fly_reembodiment import foraging

    cal = json.loads(args.calibration.read_text("utf-8"))
    for seed in args.seeds:
        config = make_config(args.test, args.arm, seed, cal)
        out = args.output / f"seed{seed}"
        metrics = foraging.run_food_seeking(config, out, DATASET)
        print(json.dumps({"seed": seed, "arm": args.arm, "foods_found": metrics["foods_found"]}))
    return 0


def _trace(folder: Path):
    return [json.loads(x) for x in (folder / "trace.jsonl").open()]


def _err_deg(row) -> float:
    upwind = row["wind_to_rad"] + math.pi
    return abs(
        math.degrees(
            math.atan2(math.sin(row["yaw_rad"] - upwind), math.cos(row["yaw_rad"] - upwind))
        )
    )


def judge(args) -> int:
    arms = sorted(p.name for p in args.root.iterdir() if p.is_dir() and p.name != "logs")
    out = {"arms": {}}
    for arm in arms:
        per = []
        for folder in sorted((args.root / arm).glob("seed*")):
            rows = _trace(folder)
            seed = int(folder.name[4:])
            if args.test == "flip":
                n = round(0.5 / 0.02)
                first = float(np.mean([_err_deg(r) for r in rows[:n]]))
                last = float(np.mean([_err_deg(r) for r in rows[-n:]]))
                per.append(
                    {
                        "seed": seed,
                        "err_first_deg": round(first, 1),
                        "err_last_deg": round(last, 1),
                        "reduction_deg": round(first - last, 1),
                        "turn_mean": round(
                            float(np.mean([r.get("cx_turn", 0.0) for r in rows])), 3
                        ),
                    }
                )
            else:
                r0 = [r for r in rows if r["food_index"] == 0]
                t_end = len(r0) * 0.02
                prog = (r0[0]["distance_to_food_mm"] - r0[-1]["distance_to_food_mm"]) / t_end
                metrics = (
                    json.loads((folder / "metrics.json").read_text("utf-8"))
                    if (folder / "metrics.json").exists()
                    else {}
                )
                per.append(
                    {
                        "seed": seed,
                        "progress_mm_s": round(prog, 3),
                        "foods_found": metrics.get(
                            "foods_found",
                            sum(1 for r in rows if r["eating"] and r["food_index"] == 0) > 0,
                        ),
                        "gate_open_fraction": round(
                            float(np.mean([r.get("smell_gate_open", False) for r in rows])), 3
                        ),
                    }
                )
        out["arms"][arm] = per
    if args.test == "flip":
        for arm, per in out["arms"].items():
            n = len(per)
            out[f"{arm}_reduced_ge_20deg"] = f"{sum(p['reduction_deg'] >= 20 for p in per)}/{n}"
    else:
        a = {p["seed"]: p["progress_mm_s"] for p in out["arms"].get("cx", [])}
        for ref in ("brain", "cx_pfl3off"):
            b = {p["seed"]: p["progress_mm_s"] for p in out["arms"].get(ref, [])}
            common = sorted(set(a) & set(b))
            out[f"cx_progress_greater_than_{ref}"] = (
                f"{sum(a[s] > b[s] for s in common)}/{len(common)}"
            )
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--test", choices=["flip", "plume"], required=True)
    r.add_argument("--arm", required=True)
    r.add_argument("--seeds", type=int, nargs="+", required=True)
    r.add_argument("--calibration", type=Path, required=True)
    r.add_argument("--output", type=Path, required=True)
    j = sub.add_parser("judge")
    j.add_argument("--test", choices=["flip", "plume"], required=True)
    j.add_argument("--root", type=Path, required=True)
    args = p.parse_args()
    return {"run": run, "judge": judge}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
