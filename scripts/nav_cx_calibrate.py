#!/usr/bin/env python3
"""Open-loop calibration for the closed-loop central-complex parts (runs/nav-cx-cal/PLAN.md).

    uv run --frozen python scripts/nav_cx_calibrate.py run --condition original --seeds 400 401 \
        --output ".../runs/nav-cx-cal/original"
    uv run --frozen python scripts/nav_cx_calibrate.py judge --root ".../runs/nav-cx-cal"

Per seed: smell dose trials (vinegar receptors 0..150 Hz, no goal) and goal trials (receptors 50 Hz,
heading bump at 0/90/180/270 degrees, phased goal at 0 degrees, each goal set). Conditions:
original, pfl3off (PFL3 silenced: gives the lean).
"""

import argparse
import json
import time
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
DOSES = (0, 10, 25, 50, 100, 150)
GOAL_ORN_HZ = 50.0
HEADS = (0, 90, 180, 270)
SETS = ("FC2", "hDeltaAIM")


def run(args) -> int:
    from fly_reembodiment import foraging
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass
    from fly_reembodiment.brain.fast import _seed
    from fly_reembodiment.navigation import GOAL_SETS

    table = al.load_annotations(args.dataset)
    ct = table.cell_type.fillna("")
    rows = al.load_rows(args.dataset)
    cx = set(table.index[table.cell_class == "CX"])
    rows = rows[rows.pre.isin(cx) & rows.post.isin(cx)]
    cmap = compass.build_compass_map(table, rows)
    column, _, _ = compass.pfl3_columns(cmap, table, rows)
    goals = {
        k: compass.goal_phases(rows, sorted(table.index[ct.isin(GOAL_SETS[k])]), column)
        for k in SETS
    }
    circuit = json.loads(Path("configs/circuits/olfactory_vinegar6_v783.json").read_text("utf-8"))
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    pfl3 = sorted(table.index[ct == "PFL3"])
    config = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    config.update(engine="fast", seed=args.seeds[0])
    if args.loop_variants:  # the walking loop's symmetry edits (brain_full in loop_parity)
        config.update(brain_balance=True, ipsi_boost=1.4, drop_one_sided=True)
    brain, _ = foraging.make_brain(config, args.dataset)
    if args.condition == "pfl3off":
        brain.silence(pfl3)
    built = brain.get_state()
    args.output.mkdir(parents=True, exist_ok=False)
    plan = [(f"dose{d}", d, None, None) for d in DOSES]
    for k in SETS:
        plan += [(f"{k}_head{h}", GOAL_ORN_HZ, k, h) for h in HEADS]
    trials, counts = [], []
    for seed in args.seeds:
        for name, orn_hz, goal, head in plan:
            brain.set_state(built)
            _seed(seed)
            stim = dict(cmap.bump(float(cmap.phase_rad[0]), 100.0))
            if head is not None:
                stim = dict(cmap.bump(float(np.radians(head)), 100.0))
                stim.update(compass.phase_bump(goals[goal], 0.0, 100.0))
            if orn_hz:
                stim.update(dict.fromkeys(orn, float(orn_hz)))
            t0 = time.perf_counter()
            brain.step(args.duration, stim)
            counts.append(brain.last_all_counts.astype(np.int32))
            trials.append({"seed": seed, "trial": name, "wall_s": time.perf_counter() - t0})
            print(json.dumps(trials[-1]), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    report = {
        "condition": args.condition,
        "loop_variants": args.loop_variants,
        "duration_s": args.duration,
        "trials": trials,
        "engine": "fast",
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    return 0


def judge(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(args.dataset)
    ct = table.cell_type.fillna("")
    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}

    def ix(ty, side=None):
        hit = ct == ty
        if side:
            hit &= table.side == side
        return np.array([pos[x] for x in table.index[hit]])

    idx = {"FB5AB": ix("FB5AB"), "DL": ix("DNa02", "left"), "DR": ix("DNa02", "right")}
    data = {}
    for f in sorted(args.root.glob("*/report.json")):
        rep = json.loads(f.read_text("utf-8"))
        c = np.load(f.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(rep["condition"], t["seed"], t["trial"])] = row / rep["duration_s"]
    seeds = sorted({k[1] for k in data})
    out = {"seeds": seeds}

    def r(cond, s, trial, g):
        return float(
            data[(cond, s, trial)][idx[g]].sum()
            if g != "FB5AB"
            else data[(cond, s, trial)][idx[g]].mean()
        )

    out["fb5ab_hz_by_dose"] = {
        str(d): round(float(np.mean([r("original", s, f"dose{d}", "FB5AB") for s in seeds])), 2)
        for d in DOSES
    }
    out["dna02_sum_left_right_by_dose_pfl3off"] = {
        str(d): [
            round(float(np.mean([r("pfl3off", s, f"dose{d}", g) for s in seeds])), 1)
            for g in ("DL", "DR")
        ]
        for d in DOSES
    }
    # lean fraction with the goal on and PFL3 silenced: sum(L - R) / sum(L + R)
    lean = {}
    for k in SETS:
        diff = sum(
            r("pfl3off", s, f"{k}_head{h}", "DL") - r("pfl3off", s, f"{k}_head{h}", "DR")
            for s in seeds
            for h in HEADS
        )
        tot = sum(
            r("pfl3off", s, f"{k}_head{h}", "DL") + r("pfl3off", s, f"{k}_head{h}", "DR")
            for s in seeds
            for h in HEADS
        )
        amp = []
        for s in seeds:
            v = np.array(
                [
                    (
                        r("original", s, f"{k}_head{h}", "DL")
                        - r("original", s, f"{k}_head{h}", "DR")
                    )
                    - (
                        r("pfl3off", s, f"{k}_head{h}", "DL")
                        - r("pfl3off", s, f"{k}_head{h}", "DR")
                    )
                    for h in HEADS
                ]
            )
            amp.append(float(v.std()))
        lean[k] = {
            "lean_fraction": round(diff / tot, 4) if tot else 0.0,
            "pfl3_part_of_dna02_LminusR_std_over_headings_hz": round(float(np.mean(amp)), 2),
        }
    out["goal_sets"] = lean
    out["chosen_goal_set"] = max(
        SETS, key=lambda k: lean[k]["pfl3_part_of_dna02_LminusR_std_over_headings_hz"]
    )
    out["chosen_lean"] = lean[out["chosen_goal_set"]]["lean_fraction"]
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--condition", choices=["original", "pfl3off"], required=True)
    r.add_argument("--seeds", type=int, nargs="+", required=True)
    r.add_argument("--duration", type=float, default=1.0)
    r.add_argument(
        "--loop-variants", action="store_true", help="balance, ipsi boost, one-sided drop"
    )
    r.add_argument("--output", type=Path, required=True)
    j = sub.add_parser("judge")
    j.add_argument("--root", type=Path, required=True)
    for x in (r, j):
        x.add_argument("--dataset", type=Path, default=DATASET)
    args = p.parse_args()
    return {"run": run, "judge": judge}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
