#!/usr/bin/env python3
"""Closed-loop eating with the leg-sugar brake (runs/feed-brake; plan in runs/feed-brake/PLAN.md).

The scene and brain of scripts/feed_closed_test.py, plus ``leg_sugar_brake``: a foot on sugar
slows walking to x0.15 until 0.5 s after the last foot leaves (stand-in for leg sweet neurons
in the nerve cord). Controls brake on any food (``any_food``), so bitter and plain food stay
under the mouth as long as sugar does and only the brain can refuse them.

    uv run --frozen python scripts/feed_brake_test.py run --condition sugar --seed 710
    uv run --frozen python scripts/feed_brake_test.py jobs > runs/feed-brake/jobs.txt
    uv run --frozen python scripts/feed_brake_test.py summary
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
# Study -> (folder, seeds). brake2 is the larger replication (runs/feed-brake2/PLAN.md).
STUDIES = {
    "brake": ("runs/feed-brake", range(710, 718)),
    "brake2": ("runs/feed-brake2", range(720, 736)),
}
STUDY = "brake"
ROOT = Path(STUDIES[STUDY][0])
CONDITIONS = {"sugar": ("sugar", False), "bitter_any": ("bitter", True), "none_any": ("none", True)}
SEEDS = STUDIES[STUDY][1]
BRAKE = {"factor": 0.15, "hold_s": 0.5}


def config(condition: str, seed: int) -> dict:
    from feed_closed_test import config as closed_config

    tastant, any_food = CONDITIONS[condition]
    c = closed_config(tastant, seed)
    c["leg_sugar_brake"] = dict(BRAKE, any_food=any_food)
    return c


def run(condition: str, seed: int) -> None:
    from fly_reembodiment import foraging

    out = ROOT / f"{condition}{seed}"
    metrics = foraging.run_food_seeking(config(condition, seed), out, DATASET)
    print(condition, seed, "ate" if metrics["found_events"] else "did not eat", flush=True)


def summary() -> dict:
    res = {}
    for c in CONDITIONS:
        for s in SEEDS:
            folder = ROOT / f"{c}{s}"
            rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
            metrics = json.loads((folder / "metrics.json").read_text("utf-8"))
            touched = [r["input_time_s"] for r in rows if r.get("labellum_on_food")]
            ate = metrics["found_events"][0]["time_s"] if metrics["found_events"] else None
            res.setdefault(c, {})[s] = {
                "contact": bool(touched),
                "first_contact_s": touched[0] if touched else None,
                "contact_s": round(len(touched) * 0.02, 2),
                "brake_s": round(sum(bool(r.get("leg_brake")) for r in rows) * 0.02, 2),
                "ate_at_s": ate,
                "contact_to_eat_s": round(ate - touched[0], 2)
                if ate is not None and touched
                else None,
                "closest_labellum_mm": min(r.get("labellum_distance_mm", 99) for r in rows),
                "max_window_spikes": max(r.get("feeding_window_spikes", 0) for r in rows),
            }
    out = {"runs": res}
    for c in CONDITIONS:
        touched = [v for v in res[c].values() if v["contact"]]
        out[c] = {
            "contact_runs": len(touched),
            "ate_runs": sum(v["ate_at_s"] is not None for v in res[c].values()),
            "ate_of_contact": sum(v["ate_at_s"] is not None for v in touched),
            "mean_contact_s": round(sum(v["contact_s"] for v in touched) / max(len(touched), 1), 2),
        }
    s, b, n = out["sugar"], out["bitter_any"], out["none_any"]
    if STUDY == "brake":
        out["primary_met"] = bool(
            s["contact_runs"] >= 4
            and s["ate_of_contact"] >= 0.75 * s["contact_runs"]
            and b["ate_runs"] <= 1
            and n["ate_runs"] == 0
        )
    else:  # brake2: judged on the runs where the mouth reached the food
        out["primary_met"] = bool(
            s["contact_runs"] >= 4
            and s["ate_of_contact"] >= 0.75 * s["contact_runs"]
            and b["contact_runs"] >= 3
            and b["ate_of_contact"] <= 1
            and n["contact_runs"] >= 3
            and n["ate_of_contact"] == 0
        )
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1))
    return out


def jobs() -> None:
    for c in CONDITIONS:
        for s in SEEDS:
            print(
                f"{c}{s}|uv run --frozen python scripts/feed_brake_test.py --study {STUDY} "
                f"run --condition {c} --seed {s}"
            )


def main() -> int:
    global STUDY, ROOT, SEEDS
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", choices=STUDIES, default="brake")
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--condition", choices=CONDITIONS, required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("summary")
    sub.add_parser("jobs")
    args = parser.parse_args()
    STUDY = args.study
    ROOT, SEEDS = Path(STUDIES[STUDY][0]), STUDIES[STUDY][1]
    if args.cmd == "run":
        run(args.condition, args.seed)
    elif args.cmd == "jobs":
        jobs()
    else:
        summary()
    return 0


if __name__ == "__main__":
    sys.exit(main())
