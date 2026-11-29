#!/usr/bin/env python3
"""Whole test (research doc step 8): does the brain fly find and eat food in the odor plume?
(runs/find-food/PLAN.md)

Scene: configs/food_brain.toml foods (sugar patches 8-21 mm away, odor puffs carried by the
wind), 30 s, the loop brain of scripts/feed_closed_test.py (sugar). Arms:
- default: the loop as it is (hand-made steering readout);
- full: plus the measured steering mapping, the separate compass model and the owner-approved
  lost-smell search stand-in (cx_model), with the antennae's wind sense on.

    uv run --frozen python scripts/find_food_test.py run --arm full --seed 990
    uv run --frozen python scripts/find_food_test.py summary
"""

import argparse
import json
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/find-food")
ARMS = ("default", "full", "full2", "full3", "full4", "full5", "full6", "full7")
SEEDS = range(990, 998)
DURATION_S = 30.0
# Real flies on sugar walk at 0.30 of their speed on water (Thoma et al. 2016 Nat Commun 7:10678,
# Fig 6i, read by eye: 3.0 vs 9.9 mm/s) and still turn (Fig 6j: 62 vs 87 deg/s). In this body a
# leg drive of 0.164 gives 0.30 of the 0.43 walking speed (1.8 of 6.0 mm/s;
# runs/tunnel/straight_sweep_low.json), so the stop scales the walking drive by 0.164 / 0.43.
MEASURED_BRAKE = {"factor": 0.38, "hold_s": 0.5}


def config(arm: str, seed: int) -> dict:
    from feed_closed_test import config as loop_config

    c = loop_config("sugar", seed)
    foods = tomllib.loads(Path("configs/food_brain.toml").read_text("utf-8"))["foods_mm"]
    c.update(max_duration_s=DURATION_S, foods_mm=foods, wind_sense_hz=80.0)
    if arm in ("full", "full2", "full3", "full4", "full5", "full6", "full7"):
        c.update(
            motor_mapping="measured",
            extra_parts=["fly_reembodiment.cx_model:factory"],
            cx_model={"search_standin": True},
        )
    if arm == "full2":  # runs/find-food/PLAN-2.md: accumulating search turns, measured smell
        from odor_dn_trace import MEASURED

        c.update(MEASURED)
        c["cx_model"] = {"search_standin": True, "search_mode": "accumulate"}
    if arm in (
        "full3",
        "full4",
        "full5",
        "full6",
        "full7",
    ):  # PLAN-3.md: search turns as pivots (runs/tunnel-cxpiv)
        c["cx_model"] = {"search_standin": True, "search_mode": "pivot"}
    if arm in (
        "full4",
        "full5",
        "full6",
        "full7",
    ):  # PLAN-4.md: real walking speed, as in the wind tunnel (6 mm/s)
        c["base_drive"] = 0.43
    if arm == "full5":  # PLAN-5.md: foot-on-sugar stop (owner-approved stand-in, 2026-11-29)
        from feed_brake_test import BRAKE

        c["leg_sugar_brake"] = dict(BRAKE)
    if arm in ("full6", "full7"):  # PLAN-6.md: the stop at the measured on-sugar walking speed
        c["leg_sugar_brake"] = dict(MEASURED_BRAKE)
    if arm == "full7":  # PLAN-6.md: plus the mouth reaching when a foot tastes sugar
        c["proboscis"] = True
        c["proboscis_leg_extension"] = {"level": 1.0, "hold_s": 0.5}
    return c


def run(arm: str, seed: int) -> None:
    from fly_reembodiment import foraging

    out = ROOT / f"{arm}{seed}"
    metrics = foraging.run_food_seeking(config(arm, seed), out, DATASET)
    print(arm, seed, "found", metrics.get("foods_found"), flush=True)


def summary() -> dict:
    out = {}
    for arm in ARMS:
        found, first, eaten = [], [], []
        for s in SEEDS:
            f = ROOT / f"{arm}{s}"
            if not (f / "metrics.json").exists():
                continue
            m = json.loads((f / "metrics.json").read_text("utf-8"))
            found.append(int(m.get("foods_found", 0)))
            rows = [json.loads(x) for x in (f / "trace.jsonl").open()]
            t_eat = next((r["input_time_s"] for r in rows if r.get("eating")), None)
            first.append(t_eat)
            eaten.append(t_eat is not None)
        out[arm] = {
            "trials": len(found),
            "trials_that_ate": int(sum(eaten)),
            "foods_found_total": int(sum(found)),
            "first_meal_s": first,
        }
    a, b = out.get("full", {}), out.get("default", {})
    out["met"] = bool(
        a and b and a["trials_that_ate"] >= 4 and a["trials_that_ate"] > b["trials_that_ate"]
    )
    a2 = out.get("full2", {})
    if a2.get("trials") == len(SEEDS):
        out["met2"] = bool(
            a2["trials_that_ate"] >= 4 and a2["trials_that_ate"] > b["trials_that_ate"]
        )
    a3 = out.get("full3", {})
    if a3.get("trials") == len(SEEDS):
        out["met3"] = bool(
            a3["trials_that_ate"] >= 4 and a3["trials_that_ate"] > b["trials_that_ate"]
        )
    a4 = out.get("full4", {})
    if a4.get("trials") == len(SEEDS):
        out["met4"] = bool(
            a4["trials_that_ate"] >= 4 and a4["trials_that_ate"] > b["trials_that_ate"]
        )
    a5 = out.get("full5", {})
    if a5.get("trials") == len(SEEDS):
        out["met5"] = bool(
            a5["trials_that_ate"] >= 4 and a5["trials_that_ate"] > b["trials_that_ate"]
        )
    for arm in ("full6", "full7"):
        a = out.get(arm, {})
        if a.get("trials") == len(SEEDS):
            out[f"met{arm[-1]}"] = bool(
                a["trials_that_ate"] >= 4 and a["trials_that_ate"] > b["trials_that_ate"]
            )
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arm", choices=ARMS, required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("summary")
    jb = sub.add_parser("jobs")
    jb.add_argument("--arms", nargs="+", choices=ARMS)
    a = p.parse_args()
    if a.cmd == "jobs":
        for arm in a.arms or ARMS:
            for s in SEEDS:
                print(
                    f"{arm}{s}|uv run --frozen python scripts/find_food_test.py run "
                    f"--arm {arm} --seed {s}"
                )
    elif a.cmd == "run":
        run(a.arm, a.seed)
    else:
        summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
