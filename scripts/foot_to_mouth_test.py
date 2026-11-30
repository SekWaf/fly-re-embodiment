#!/usr/bin/env python3
"""Short test: from a foot on the sugar to eating (runs/foot-to-mouth; plan in its PLAN.md).

The brain fly of the whole food test (scripts/find_food_test.py arm full6: real walking speed,
pivot search turns, the foot-on-sugar stop at the measured on-sugar speed) starts 3.5 mm from
one sugar patch, ahead and to the side by ``offset`` mm, for 4 s. Body-only straight walking
(scratchpad contact_geom.py, 2026-11-29) puts the first contact on the left front foot for
offsets 0 and 1.0 (the mouth would pass 0.67 mm inside / 0.24 mm outside the patch edge) and on
the left middle foot for 2.0 (mouth 1.22 mm outside). Arms:
- stop015: the stop as in food test 5 (x0.15, hand-made): reproduces the freeze;
- stop: the stop at the measured on-sugar walking speed (x0.38 drive = 0.30 of the speed);
- stop_mouth: plus the movable proboscis, driven by the brain's proboscis motor neurons only;
- stop_mouth_leg: plus the stand-in "a foot on sugar extends the proboscis" (level 1, 0.5 s).

    uv run --frozen python scripts/foot_to_mouth_test.py run --arm stop --offset 1.0 --seed 1200
    uv run --frozen python scripts/foot_to_mouth_test.py jobs > runs/foot-to-mouth/jobs.txt
    uv run --frozen python scripts/foot_to_mouth_test.py summary
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/foot-to-mouth")
ARMS = (
    "stop015",
    "stop",
    "stop_mouth",
    "stop_mouth_leg",
    "stop015_mouth_leg",  # PLAN-2.md
    "stop015_mouth_leg_aim",  # PLAN-2.md: plus the head and mouth aim stand-in
    "stop015_mouth_leg_reach",  # PLAN-3.md: stop015_mouth_leg plus the measured feeding reach
)
OFFSETS = (0.0, 0.6, 1.0, 2.0)
SEEDS = (1200,)
AHEAD_MM = 3.5
DURATION_S = 4.0
PATCH_RADIUS_MM = 0.8


def config(arm: str, offset: float, seed: int) -> dict:
    from feed_brake_test import BRAKE
    from find_food_test import config as food_config

    c = food_config("full6", seed)
    c.update(foods_mm=[[AHEAD_MM, offset]], max_duration_s=DURATION_S)
    if arm.startswith("stop015"):
        c["leg_sugar_brake"] = dict(BRAKE)
    if "_mouth" in arm:
        c["proboscis"] = True
    if "_mouth_leg" in arm:
        c["proboscis_leg_extension"] = {"level": 1.0, "hold_s": 0.5}
    if arm.endswith("_aim"):
        c["proboscis_head_aim"] = {"hold_s": 0.5}
    if arm.endswith("_reach"):  # Corrales-Carvajal 2016: head centre within 1 mm of the edge
        c["feeding_reach"] = {"head_mm": 1.0, "min_extension": 0.5}
    return c


def folder(arm: str, offset: float, seed: int) -> Path:
    return ROOT / f"{arm}_y{offset:g}_{seed}"


def run(arm: str, offset: float, seed: int) -> None:
    from fly_reembodiment import foraging

    metrics = foraging.run_food_seeking(
        config(arm, offset, seed), folder(arm, offset, seed), DATASET
    )
    print(arm, offset, seed, "ate" if metrics["found_events"] else "did not eat", flush=True)


def describe(rows: list) -> dict:
    """Foot contact -> stop -> mouth -> eat, from one trial's trace."""

    def first(key):
        return next((r for r in rows if r.get(key)), None)

    foot, mouth, meal = first("feet_on_food"), first("labellum_on_food"), first("eating")
    dt = rows[1]["input_time_s"] - rows[0]["input_time_s"]
    before = [r for r in rows if not r.get("eating")]
    edge = min(r.get("labellum_distance_mm", 99.0) for r in rows) - PATCH_RADIUS_MM
    out = {
        "first_foot": (round(foot["input_time_s"], 2), foot["feet_on_food"]) if foot else None,
        "stop_s": round(sum(bool(r.get("leg_brake")) for r in rows) * dt, 2),
        "first_mouth_s": round(mouth["input_time_s"], 2) if mouth else None,
        "mouth_on_s": round(sum(bool(r.get("labellum_on_food")) for r in rows) * dt, 2),
        "mouth_closest_to_edge_mm": round(edge, 2),
        "max_brain_extension": round(max(r.get("proboscis_extension", 0.0) for r in rows), 2),
        "leg_extension_s": round(sum(bool(r.get("leg_proboscis_drive")) for r in rows) * dt, 2),
        "aim_s": round(sum(bool(r.get("mouth_aim")) for r in rows) * dt, 2),
        "max_head_turn_rad": round(max(abs(r.get("head_yaw", 0.0)) for r in rows), 3),
        "max_feeding_spikes_before_meal": max(
            (int(r.get("feeding_window_spikes") or 0) for r in before), default=0
        ),
        "first_meal_s": round(meal["input_time_s"], 2) if meal else None,
    }
    if meal:
        out["outcome"] = "ate"
    elif mouth:
        out["outcome"] = "mouth on sugar, brain did not start eating"
    elif foot:
        out["outcome"] = f"foot on sugar, mouth never reached ({edge:.2f} mm short)"
    else:
        out["outcome"] = "never touched the sugar"
    return out


def summary() -> dict:
    res = {}
    for arm in ARMS:
        for y in OFFSETS:
            for s in SEEDS:
                f = folder(arm, y, s)
                if not (f / "metrics.json").exists():
                    res[f.name] = "missing or unfinished"
                    continue
                rows = [json.loads(x) for x in (f / "trace.jsonl").open()]
                res[f.name] = describe(rows)
    (ROOT / "summary.json").write_text(json.dumps(res, indent=1), "utf-8")
    for k, v in res.items():
        print(k, json.dumps(v))
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arm", choices=ARMS, required=True)
    r.add_argument("--offset", type=float, required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("summary")
    jb = sub.add_parser("jobs")
    jb.add_argument("--arms", nargs="+", choices=ARMS)
    jb.add_argument("--offsets", nargs="+", type=float)
    a = p.parse_args()
    if a.cmd == "jobs":
        for y in a.offsets or OFFSETS:
            for arm in a.arms or ARMS:
                for s in SEEDS:
                    print(
                        f"{arm}_y{y:g}_{s}|uv run --frozen python scripts/foot_to_mouth_test.py "
                        f"run --arm {arm} --offset {y:g} --seed {s}"
                    )
    elif a.cmd == "run":
        run(a.arm, a.offset, a.seed)
    else:
        summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
