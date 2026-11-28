#!/usr/bin/env python3
"""Heading bump x PHASED goal -> PFL3 -> DNa02 (runs/nav-phased/PLAN.md).

    uv run --frozen python scripts/nav_phased_test.py run --condition original --seeds 310 311 \
        --output "C:/My Projects (AW)/fly-re-embodiment/runs/nav-phased/original"
    uv run --frozen python scripts/nav_phased_test.py judge --root ".../runs/nav-phased"

Goal neurons carry a phase from the wiring (brain/compass.py: PFL3 columns from left-right
pairing, goal phase = circular mean of the PFL3 column phases a neuron feeds; hDeltaC via
FC2B). Goal "at g" drives the goal neurons within 90 degrees of g, cosine-weighted.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
HEADINGS = 8
GOAL_SETS = {"FC2": ["FC2A", "FC2B", "FC2C"], "hDeltaAIM": ["hDeltaA", "hDeltaI", "hDeltaM"]}
GOAL_DEG = (0, 180)
RATE = 100.0


def setup(dataset):
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass

    table = al.load_annotations(dataset)
    ct = table.cell_type.fillna("")
    rows = al.load_rows(dataset)
    cx = set(table.index[table.cell_class == "CX"])
    rows = rows[rows.pre.isin(cx) & rows.post.isin(cx)]
    cmap = compass.build_compass_map(table, rows)
    column, gaps, cos = compass.pfl3_columns(cmap, table, rows)
    goal = {}
    for name, types in GOAL_SETS.items():
        ids = sorted(table.index[ct.isin(types)])
        goal[name] = compass.goal_phases(rows, ids, column)
    fc2b = goal["FC2"]  # hDeltaC feeds FC2B: phase through FC2B
    fc2b = {i: p for i, p in fc2b.items() if ct[i] == "FC2B"}
    goal["hDeltaC"] = compass.goal_phases(rows, sorted(table.index[ct == "hDeltaC"]), fc2b)
    g = {"PFL3_left": [], "PFL3_right": [], "DNa02_left": [], "DNa02_right": []}
    for ty in ("PFL3", "DNa02"):
        for side in ("left", "right"):
            g[f"{ty}_{side}"] = sorted(table.index[(ct == ty) & (table.side == side)])
    info = {
        "pfl3_pair_gap_deg": [round(x) for x in sorted(gaps)],
        "pair_cosine": round(cos, 3),
        "goal_neurons": {k: len(v) for k, v in goal.items()},
    }
    return cmap, goal, g, info, compass


def run(args) -> int:
    from fly_reembodiment.brain.fast import FastBrain

    cmap, goal, g, info, compass = setup(args.dataset)
    all_ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    shuffled = 1 if args.condition == "shuffled" else None
    brain = FastBrain(args.dataset, all_ids, seed=args.seeds[0], shuffled_seed=shuffled)
    args.output.mkdir(parents=True, exist_ok=False)
    trials, counts = [], []
    for seed in args.seeds:
        plan = [("baseline", None, None, None)]
        plan += [(f"H{h}", h, None, None) for h in range(HEADINGS)]
        for name in goal:
            for gd in GOAL_DEG:
                plan.append((f"G_{name}@{gd}", None, name, gd))
                plan += [(f"H{h}+{name}@{gd}", h, name, gd) for h in range(HEADINGS)]
        for label, h, name, gd in plan:
            brain.reset(seed=seed)
            if args.condition == "pfl3off":
                brain.silence(g["PFL3_left"] + g["PFL3_right"])
            stim = {}
            if h is not None:
                stim.update(cmap.bump(float(cmap.phase_rad[2 * h]), RATE))
            if name is not None:
                stim.update(compass.phase_bump(goal[name], np.radians(gd), RATE))
            t0 = time.perf_counter()
            brain.step(args.duration, stim)
            counts.append(brain.last_all_counts.astype(np.int32))
            trials.append({"seed": seed, "trial": label, "wall_s": time.perf_counter() - t0})
            print(json.dumps(trials[-1]), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    report = {
        "condition": args.condition,
        "duration_s": args.duration,
        "rate_hz": RATE,
        "engine": "fast",
        "info": info,
        "trials": trials,
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1, default=str), "utf-8")
    return 0


def judge(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(args.dataset)
    ct = table.cell_type.fillna("")
    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}
    idx = {}
    for ty in ("PFL3", "DNa02"):
        for side in ("left", "right"):
            idx[f"{ty}_{side}"] = np.array(
                [pos[x] for x in table.index[(ct == ty) & (table.side == side)]]
            )
    data = {}
    for folder in sorted(args.root.glob("*/report.json")):
        rep = json.loads(folder.read_text("utf-8"))
        c = np.load(folder.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(rep["condition"], t["seed"], t["trial"])] = row / rep["duration_s"]
    conds = sorted({k[0] for k in data})
    seeds = sorted({k[1] for k in data})

    def rate(cond, s, trial, grp):
        return float(data[(cond, s, trial)][idx[grp]].mean())

    def pfl3(cond, s, trial):
        return (rate(cond, s, trial, "PFL3_left") + rate(cond, s, trial, "PFL3_right")) / 2

    def d02(cond, s, trial):
        return rate(cond, s, trial, "DNa02_left") - rate(cond, s, trial, "DNa02_right")

    out = {"seeds": seeds, "conditions": conds, "goals": {}}
    sets = sorted({k[2].split("+")[1].split("@")[0] for k in data if "+" in k[2]})
    for name in sets:
        res = {}
        for cond in conds:
            r = {}
            for gd in GOAL_DEG:
                tag = f"{name}@{gd}"
                lift = np.array(
                    [
                        [
                            pfl3(cond, s, f"H{h}+{tag}")
                            - max(pfl3(cond, s, f"H{h}"), pfl3(cond, s, f"G_{tag}"))
                            for h in range(HEADINGS)
                        ]
                        for s in seeds
                    ]
                )
                dd = np.array(
                    [
                        [
                            d02(cond, s, f"H{h}+{tag}") - d02(cond, s, f"H{h}")
                            for h in range(HEADINGS)
                        ]
                        for s in seeds
                    ]
                )
                raw = np.array(
                    [
                        [
                            d02(cond, s, f"H{h}+{tag}")
                            - d02(cond, s, f"H{h}")
                            - d02(cond, s, f"G_{tag}")
                            + d02(cond, s, "baseline")
                            for h in range(HEADINGS)
                        ]
                        for s in seeds
                    ]
                )
                by = {
                    side: [
                        round(
                            float(
                                np.mean(
                                    [rate(cond, s, f"H{h}+{tag}", f"PFL3_{side}") for s in seeds]
                                )
                            ),
                            2,
                        )
                        for h in range(HEADINGS)
                    ]
                    for side in ("left", "right")
                }
                best = int(lift.mean(0).argmax())
                pred = np.sign(np.sin(np.radians(45 * np.arange(HEADINGS) - gd)))
                strong = np.abs(np.sin(np.radians(45 * np.arange(HEADINGS) - gd))) > 0.7
                agree = ((np.sign(raw) == pred[None, :]) & strong[None, :]).sum(0)
                r[str(gd)] = {
                    "lift_by_heading": lift.mean(0).round(2).tolist(),
                    "best_heading_idx": best,
                    "best_lift_hz": float(lift.mean(0).max().round(2)),
                    "seeds_lift_ge_2_at_best": int((lift[:, best] >= 2).sum()),
                    "pfl3_by_heading": by,
                    "dna02_LminusR_conjunction_part_by_heading": raw.mean(0).round(2).tolist(),
                    "dna02_LminusR_vs_heading_alone": dd.mean(0).round(2).tolist(),
                    "seeds_agreeing_with_predicted_sign_at_strong_headings": agree[strong].tolist(),
                }
            res[cond] = r
        if "original" in res and "shuffled" in res:
            r0 = res["original"]["0"]
            b = r0["best_heading_idx"]
            wins = sum(
                pfl3("original", s, f"H{b}+{name}@0") > pfl3("shuffled", s, f"H{b}+{name}@0")
                for s in seeds
            )
            r1 = bool(r0["best_lift_hz"] >= 2 and r0["seeds_lift_ge_2_at_best"] >= 7 and wins >= 7)
            agree0 = r0["seeds_agreeing_with_predicted_sign_at_strong_headings"]
            agree1 = res["original"]["180"]["seeds_agreeing_with_predicted_sign_at_strong_headings"]
            r3 = bool(min(agree0) >= 7 and min(agree1) >= 7)
            res["judged"] = {
                "R1_pfl3_conjunction": r1,
                "beats_shuffled_in": int(wins),
                "R3_dna02_sign_follows_heading_minus_goal": r3,
            }
        out["goals"][name] = res
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--condition", choices=["original", "shuffled", "pfl3off"], required=True)
    r.add_argument("--seeds", type=int, nargs="+", required=True)
    r.add_argument("--duration", type=float, default=1.0)
    r.add_argument("--output", type=Path, required=True)
    j = sub.add_parser("judge")
    j.add_argument("--root", type=Path, required=True)
    for x in (r, j):
        x.add_argument("--dataset", type=Path, default=DATASET)
    args = p.parse_args()
    return {"run": run, "judge": judge}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
