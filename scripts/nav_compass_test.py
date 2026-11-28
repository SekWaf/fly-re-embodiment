#!/usr/bin/env python3
"""Does heading x goal drive PFL3, and does PFL3 -> DNa02 flip with the heading? (runs/nav-compass/PLAN.md)

    uv run --frozen python scripts/nav_compass_test.py run --condition original --seeds 300 301 \
        --output "C:/My Projects (AW)/fly-re-embodiment/runs/nav-compass/original"
    uv run --frozen python scripts/nav_compass_test.py judge --root ".../runs/nav-compass"

Per seed: baseline; heading bump alone at 8 headings; each goal set alone; each goal set
with the bump at 8 headings. Conditions: original, shuffled (wiring shuffled), pfl3off
(PFL3 silenced), d7off (Delta7 silenced; exploratory, to see whether its inhibition blocks).
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
HEADINGS = 8  # bump centres at k * 45 degrees on the EPG ring
GOALS = {
    "FC2B": ["FC2B"],
    "FC2": ["FC2A", "FC2B", "FC2C"],
    "hDeltaAIM": ["hDeltaA", "hDeltaI", "hDeltaM"],
    "hDeltaC": ["hDeltaC"],
}
RATE = 100.0


def groups(table):
    ct = table.cell_type.fillna("")
    g = {}
    for name, types in GOALS.items():
        g[name] = sorted(table.index[ct.isin(types)])
    for ty in ("PFL3", "PFL2", "DNa02", "DNa01", "Delta7", "FC2B"):
        for side in ("left", "right"):
            g[f"{ty}_{side}"] = sorted(table.index[(ct == ty) & (table.side == side)])
    return g


def run(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass
    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.slots import acquire_brain_slot

    table = al.load_annotations(args.dataset)
    rows = al.load_rows(args.dataset)
    cx = set(table.index[table.cell_class == "CX"])
    cmap = compass.build_compass_map(table, rows[rows.pre.isin(cx) & rows.post.isin(cx)])
    del rows
    g = groups(table)
    acquire_brain_slot(f"nav-compass-{args.condition}")
    all_ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    shuffled = 1 if args.condition == "shuffled" else None
    brain = FastBrain(args.dataset, all_ids, seed=args.seeds[0], shuffled_seed=shuffled)
    args.output.mkdir(parents=True, exist_ok=False)
    trials, counts = [], []
    for seed in args.seeds:
        plan = [("baseline", None, None)]
        for h in range(HEADINGS):
            plan.append((f"H{h}", h, None))
        for goal in GOALS:
            plan.append((f"G_{goal}", None, goal))
            for h in range(HEADINGS):
                plan.append((f"H{h}+{goal}", h, goal))
        for name, h, goal in plan:
            brain.reset(seed=seed)
            if args.condition == "pfl3off":
                brain.silence(g["PFL3_left"] + g["PFL3_right"])
            if args.condition == "d7off":
                brain.silence(g["Delta7_left"] + g["Delta7_right"])
            stim = {}
            if h is not None:  # ring position 2h is heading h * 45 degrees
                stim.update(cmap.bump(float(cmap.phase_rad[2 * h]), RATE))
            if goal is not None:
                stim.update(dict.fromkeys(g[goal], RATE))
            t0 = time.perf_counter()
            brain.step(args.duration, stim)
            counts.append(brain.last_all_counts.astype(np.int32))
            trials.append({"seed": seed, "trial": name, "wall_s": time.perf_counter() - t0})
            print(json.dumps(trials[-1]), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    report = {
        "condition": args.condition,
        "duration_s": args.duration,
        "rate_hz": RATE,
        "engine": "fast",
        "trials": trials,
        "ids": {k: len(v) for k, v in g.items()},
        "compass_group_sizes": cmap.group_sizes,
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1, default=str), "utf-8")
    return 0


def judge(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(args.dataset)
    g = groups(table)
    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}
    idx = {k: np.array([pos[x] for x in v]) for k, v in g.items()}
    data = {}
    for folder in sorted(args.root.glob("*/report.json")):
        rep = json.loads(folder.read_text("utf-8"))
        c = np.load(folder.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(rep["condition"], t["seed"], t["trial"])] = row / rep["duration_s"]
    conds = sorted({k[0] for k in data})
    seeds = sorted({k[1] for k in data})

    def rate(cond, seed, trial, grp):
        return float(data[(cond, seed, trial)][idx[grp]].mean())

    def pfl3(cond, seed, trial):
        return float(
            np.mean([rate(cond, seed, trial, "PFL3_left"), rate(cond, seed, trial, "PFL3_right")])
        )

    def d02(cond, seed, trial):  # DNa02 left minus right
        return rate(cond, seed, trial, "DNa02_left") - rate(cond, seed, trial, "DNa02_right")

    out = {"seeds": seeds, "conditions": conds, "goals": {}}
    for goal in GOALS:
        res = {}
        for cond in conds:
            if (cond, seeds[0], f"G_{goal}") not in data:
                continue
            lift = np.zeros((len(seeds), HEADINGS))
            dd = np.zeros((len(seeds), HEADINGS))
            for si, s in enumerate(seeds):
                for h in range(HEADINGS):
                    both = pfl3(cond, s, f"H{h}+{goal}")
                    lift[si, h] = both - max(pfl3(cond, s, f"H{h}"), pfl3(cond, s, f"G_{goal}"))
                    dd[si, h] = d02(cond, s, f"H{h}+{goal}") - d02(cond, s, "baseline")
            res[cond] = {
                "pfl3_conjunction_lift_by_heading_mean": lift.mean(0).round(2).tolist(),
                "best_heading": int(lift.mean(0).argmax()),
                "best_lift_hz": float(lift.mean(0).max().round(2)),
                "seeds_with_lift_ge_2_at_best": int((lift[:, lift.mean(0).argmax()] >= 2).sum()),
                "pfl3_rate_by_heading": [
                    round(float(np.mean([pfl3(cond, s, f"H{h}+{goal}") for s in seeds])), 2)
                    for h in range(HEADINGS)
                ],
                "dna02_LminusR_by_heading_mean": dd.mean(0).round(2).tolist(),
                "dna02_LminusR_by_heading_seeds_positive": (dd > 0).sum(0).tolist(),
            }
        if "original" in res and "shuffled" in res:
            o = res["original"]
            h = o["best_heading"]
            wins = sum(
                pfl3(c, s, f"H{h}+{goal}") > pfl3("shuffled", s, f"H{h}+{goal}")
                for s in seeds
                for c in ["original"]
            )
            d = np.array(o["dna02_LminusR_by_heading_seeds_positive"])
            n = len(seeds)
            flip = bool(((d >= 7 * n / 8).any()) and ((d <= n / 8).any()))
            o["judged"] = {
                "R1_pfl3_carries": bool(
                    o["best_lift_hz"] >= 2 and o["seeds_with_lift_ge_2_at_best"] >= 7 and wins >= 7
                ),
                "beats_shuffled_in": int(wins),
                "R3_dna02_sign_flips_with_heading": flip,
            }
        out["goals"][goal] = res
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument(
        "--condition", choices=["original", "shuffled", "pfl3off", "d7off"], required=True
    )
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
