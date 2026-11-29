#!/usr/bin/env python3
"""Closed-loop eating with a movable proboscis (runs/feed-proboscis; plan in its PLAN.md).

The scene, brain and leg-sugar brake of scripts/feed_brake_test.py (study brake2), plus
``proboscis = true``: the body gets rostrum and haustellum joints driven by the brain's 24
proboscis motor neurons, and taste contact comes from the real labellum tip. The control arm
``sugar_frozen`` keeps the real tip position but never extends (separates tip geometry from
extension).

    uv run --frozen python scripts/feed_proboscis_test.py run --condition sugar --seed 740
    uv run --frozen python scripts/feed_proboscis_test.py jobs > runs/feed-proboscis/jobs.txt
    uv run --frozen python scripts/feed_proboscis_test.py summary
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/feed-proboscis")
SEEDS = range(740, 756)
# condition -> (tastant, brake on any food, proboscis frozen)
CONDITIONS = {
    "sugar": ("sugar", False, False),
    "bitter_any": ("bitter", True, False),
    "none_any": ("none", True, False),
    "sugar_frozen": ("sugar", False, True),
}
BRAKE = {"factor": 0.15, "hold_s": 0.5}
# Study "leg" (runs/feed-proboscis2/PLAN.md): the same, plus a foot on sugar extends the proboscis
# (stand-in), new seeds, no frozen control.
LEG_EXTENSION = {"level": 1.0, "hold_s": 0.5}
STUDY = "base"


def use_leg_study() -> None:
    global STUDY, ROOT, SEEDS, CONDITIONS
    STUDY, ROOT, SEEDS = "leg", Path("runs/feed-proboscis2"), range(760, 776)
    CONDITIONS = {k: v for k, v in CONDITIONS.items() if k != "sugar_frozen"}


def use_hinge_study() -> None:
    """Study "hinge" (runs/feed-proboscis3/PLAN.md): the base test again, with the fixed haustellum
    hinge, new seeds, same four conditions and same rules."""
    global STUDY, ROOT, SEEDS
    STUDY, ROOT, SEEDS = "hinge", Path("runs/feed-proboscis3"), range(780, 796)


def config(condition: str, seed: int) -> dict:
    from feed_closed_test import config as closed_config

    tastant, any_food, frozen = CONDITIONS[condition]
    c = closed_config(tastant, seed)
    c["leg_sugar_brake"] = dict(BRAKE, any_food=any_food)
    c["proboscis"] = True
    c["proboscis_frozen"] = frozen
    if STUDY == "leg":
        c["proboscis_leg_extension"] = dict(LEG_EXTENSION)
    return c


def run(condition: str, seed: int, root: Path = ROOT) -> None:
    from fly_reembodiment import foraging

    out = root / f"{condition}{seed}"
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
                "ate_at_s": ate,
                "closest_labellum_mm": min(r.get("labellum_distance_mm", 99) for r in rows),
                "max_window_spikes": max(r.get("feeding_window_spikes", 0) for r in rows),
                "max_extension": max(r.get("proboscis_extension", 0.0) for r in rows),
            }
    out = {"runs": res}
    for c in CONDITIONS:
        touched = [v for v in res[c].values() if v["contact"]]
        out[c] = {
            "contact_runs": len(touched),
            "missed_runs": len(res[c]) - len(touched),
            "ate_runs": sum(v["ate_at_s"] is not None for v in res[c].values()),
            "ate_of_contact": sum(v["ate_at_s"] is not None for v in touched),
            "mean_max_extension": round(
                sum(v["max_extension"] for v in res[c].values()) / len(res[c]), 3
            ),
        }
    s, b, n = out["sugar"], out["bitter_any"], out["none_any"]
    # Rules are in runs/feed-proboscis/PLAN.md (written before the runs).
    out["rules"] = {
        "R1_fewer_misses_than_5_of_16": s["missed_runs"] <= 4,
        "R2_sugar_eaten_75pct_of_contact": s["contact_runs"] >= 4
        and s["ate_of_contact"] >= 0.75 * s["contact_runs"],
        "R3_bitter_not_eaten": b["contact_runs"] >= 3 and b["ate_of_contact"] <= 1,
        "R4_plain_not_eaten": n["contact_runs"] >= 3 and n["ate_of_contact"] == 0,
        "R5_proboscis_extended_when_eating": sum(
            v["max_extension"] >= 0.5 for v in res["sugar"].values() if v["ate_at_s"] is not None
        )
        >= 0.75 * max(s["ate_runs"], 1),
        "R6_bitter_and_plain_stay_retracted": all(
            v["max_extension"] < 0.2 for c in ("bitter_any", "none_any") for v in res[c].values()
        ),
    }
    out["primary_met"] = all(out["rules"].values())
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1))
    return out


def jobs() -> None:
    for c in CONDITIONS:
        for s in SEEDS:
            print(
                f"{c}{s}|uv run --frozen python scripts/feed_proboscis_test.py "
                f"--study {STUDY} run --condition {c} --seed {s}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--study", choices=("base", "leg", "hinge"), default="base")
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--condition", required=True)
    r.add_argument("--seed", type=int, required=True)
    r.add_argument("--root", type=Path, help="output folder (scratch runs)")
    sub.add_parser("summary")
    sub.add_parser("jobs")
    args = parser.parse_args()
    if args.study == "leg":
        use_leg_study()
    elif args.study == "hinge":
        use_hinge_study()
    if args.cmd == "run":
        if args.condition not in CONDITIONS:
            raise SystemExit(f"condition must be one of {sorted(CONDITIONS)}")
        run(args.condition, args.seed, args.root or ROOT)
    elif args.cmd == "jobs":
        jobs()
    else:
        summary()
    return 0


if __name__ == "__main__":
    sys.exit(main())
