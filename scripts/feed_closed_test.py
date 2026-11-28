#!/usr/bin/env python3
"""Closed-loop eating decided by the brain: sugar vs bitter vs plain food (runs/feed-closed).

One food straight ahead; the walking runs' brain settings; ``eating_rule = "brain"``: the
labellum touching food drives labellar taste neurons and eating starts only when the
proboscis motor neurons reach the calibrated threshold.

    uv run --frozen python scripts/feed_closed_test.py run --tastant sugar --seed 700
    uv run --frozen python scripts/feed_closed_test.py summary
"""

import argparse
import json
import sys
import tomllib
from pathlib import Path

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/feed-closed")
TASTANTS = ("sugar", "bitter", "none")
SEEDS = range(700, 708)


def config(tastant: str, seed: int) -> dict:
    c = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    c.update(
        engine="fast",
        seed=seed,
        video=False,
        max_duration_s=3.0,
        foods_mm=[[3.5, 0.0]],
        brain_balance=True,
        ipsi_boost=1.4,
        antennal_lobe="cut",
        receptor_factor=0.16,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        drop_one_sided=True,
        navigation="plume",
        dn_drive_hz=400.0,
        encoder="hill",
        encoder_ec50=0.2,
        steer_scale_hz=20.0,
        steer_tau_s=0.3,
        eating_rule="brain",
        tastant=tastant,
    )
    return c


def run(tastant: str, seed: int) -> None:
    from fly_reembodiment import foraging

    out = ROOT / f"{tastant}{seed}"
    metrics = foraging.run_food_seeking(config(tastant, seed), out, DATASET)
    print(tastant, seed, "ate" if metrics["found_events"] else "did not eat", flush=True)


def summary() -> dict:
    res = {}
    for t in TASTANTS:
        for s in SEEDS:
            folder = ROOT / f"{t}{s}"
            rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
            metrics = json.loads((folder / "metrics.json").read_text("utf-8"))
            touched = [r["input_time_s"] for r in rows if r.get("labellum_on_food")]
            ate = metrics["found_events"][0]["time_s"] if metrics["found_events"] else None
            res.setdefault(t, {})[s] = {
                "contact": bool(touched),
                "first_contact_s": touched[0] if touched else None,
                "contact_s": round(len(touched) * 0.02, 2),
                "ate_at_s": ate,
                "closest_labellum_mm": min(r.get("labellum_distance_mm", 99) for r in rows),
            }
    out = {"runs": res}
    for t in TASTANTS:
        touched = [v for v in res[t].values() if v["contact"]]
        out[t] = {
            "contact_runs": len(touched),
            "ate_runs": sum(v["ate_at_s"] is not None for v in res[t].values()),
            "ate_of_contact": sum(v["ate_at_s"] is not None for v in touched),
        }
    s, b, n = out["sugar"], out["bitter"], out["none"]
    out["primary_met"] = bool(
        s["contact_runs"] >= 4
        and s["ate_of_contact"] >= 0.75 * s["contact_runs"]
        and b["ate_runs"] <= 1
        and n["ate_runs"] == 0
    )
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "runs"}, indent=1))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--tastant", choices=TASTANTS, required=True)
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("summary")
    args = parser.parse_args()
    if args.cmd == "run":
        run(args.tastant, args.seed)
    else:
        summary()
    return 0


if __name__ == "__main__":
    sys.exit(main())
