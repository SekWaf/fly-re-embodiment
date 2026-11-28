#!/usr/bin/env python3
"""Vinegar smell + wind + heading through the source brain, stage by stage (runs/nav-odorwind/PLAN.md).

    uv run --frozen python scripts/nav_odor_wind_test.py run --seeds 320 321 --output ".../original"
    uv run --frozen python scripts/nav_odor_wind_test.py judge --root ".../runs/nav-odorwind"

No antennal-lobe cut, no receptor factor. Trials per seed: odor {off, on} x wind {none, from 0,
90, 180, 270 deg relative to the body, felt by Johnston's organ} x heading bump {0, 180 deg}.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ODOR_HZ = 100.0
WINDS = (None, 0, 90, 180, 270)
HEADS = (0, 180)
READ = {
    "FB5AB": ["FB5AB"],
    "hDeltaC": ["hDeltaC"],
    "FC2B": ["FC2B"],
    "hDeltaM": ["hDeltaM"],
    "PFL3": ["PFL3"],
    "PFL2": ["PFL2"],
    "DNa02": ["DNa02"],
    "DNa01": ["DNa01"],
    "EPG": ["EPG"],
    "Delta7": ["Delta7"],
    "PFNa": ["PFNa"],
    "PFNp": ["PFNp"],
    "LNO": ["LNO1", "LNO2", "LNOa"],
}


def groups(table):
    ct = table.cell_type.fillna("")
    g = {}
    for name, types in READ.items():
        for side in ("left", "right"):
            g[f"{name}_{side}"] = sorted(table.index[ct.isin(types) & (table.side == side)])
    return g


def run(args) -> int:
    import math

    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass
    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.senses import WindSense, jo_wind_ids

    table = al.load_annotations(args.dataset)
    rows = al.load_rows(args.dataset)
    cx = set(table.index[table.cell_class == "CX"])
    cmap = compass.build_compass_map(table, rows[rows.pre.isin(cx) & rows.post.isin(cx)])
    del rows
    circuit = json.loads(Path("configs/circuits/olfactory_vinegar6_v783.json").read_text("utf-8"))
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    wind = WindSense(jo_wind_ids(table))
    all_ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    brain = FastBrain(args.dataset, all_ids, seed=args.seeds[0])
    args.output.mkdir(parents=True, exist_ok=False)
    trials, counts = [], []
    for seed in args.seeds:
        for odor in (0, 1):
            for w in WINDS:
                for h in HEADS:
                    brain.reset(seed=seed)
                    stim = dict(cmap.bump(float(cmap.phase_rad[int(h / 22.5)]), 100.0))
                    if odor:
                        stim.update(dict.fromkeys(orn, ODOR_HZ))
                    if w is not None:  # bearing the wind comes from, relative to the body
                        stim.update(wind.stimulus(math.radians(w), 0.0))
                    t0 = time.perf_counter()
                    brain.step(args.duration, stim)
                    counts.append(brain.last_all_counts.astype(np.int32))
                    trials.append(
                        {
                            "seed": seed,
                            "trial": f"odor{odor}_wind{w}_head{h}",
                            "wall_s": time.perf_counter() - t0,
                        }
                    )
                    print(json.dumps(trials[-1]), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    report = {"duration_s": args.duration, "engine": "fast", "odor_hz": ODOR_HZ, "trials": trials}
    (args.output / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    return 0


def judge(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(args.dataset)
    g = groups(table)
    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}
    idx = {k: np.array([pos[x] for x in v]) for k, v in g.items()}
    data = {}
    for f in sorted(args.root.glob("*/report.json")):
        rep = json.loads(f.read_text("utf-8"))
        c = np.load(f.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(t["seed"], t["trial"])] = row / rep["duration_s"]
    seeds = sorted({k[0] for k in data})

    def rate(s, trial, grp):
        return float(data[(s, trial)][idx[grp]].mean())

    def lr(s, trial, name):
        return rate(s, trial, f"{name}_left") - rate(s, trial, f"{name}_right")

    out = {"seeds": seeds, "stage_rates_odor_on_vs_off_mean_over_trials": {}}
    for name in READ:
        on = [
            np.mean([rate(s, f"odor1_wind{w}_head{h}", f"{name}_{sd}") for sd in ("left", "right")])
            for s in seeds
            for w in WINDS
            for h in HEADS
        ]
        off = [
            np.mean([rate(s, f"odor0_wind{w}_head{h}", f"{name}_{sd}") for sd in ("left", "right")])
            for s in seeds
            for w in WINDS
            for h in HEADS
        ]
        out["stage_rates_odor_on_vs_off_mean_over_trials"][name] = {
            "odor_on_hz": round(float(np.mean(on)), 2),
            "odor_off_hz": round(float(np.mean(off)), 2),
        }
    # wind-side steering: DNa02 left-minus-right, wind from 90 (left) minus from 270 (right)
    res = {}
    for odor in (0, 1):
        per = []
        for s in seeds:
            d = np.mean(
                [
                    lr(s, f"odor{odor}_wind90_head{h}", "DNa02")
                    - lr(s, f"odor{odor}_wind270_head{h}", "DNa02")
                    for h in HEADS
                ]
            )
            per.append(float(d))
        res[f"odor{odor}"] = {
            "dna02_LR_wind_from_left_minus_right_by_seed": [round(x, 1) for x in per],
            "positive_in": int(sum(x > 0 for x in per)),
            "negative_in": int(sum(x < 0 for x in per)),
            "mean": round(float(np.mean(per)), 2),
        }
    out["wind_side_steering"] = res
    on_gate = [
        float(
            np.mean(
                [
                    abs(lr(s, f"odor1_wind{w}_head{h}", "DNa02"))
                    - abs(lr(s, f"odor0_wind{w}_head{h}", "DNa02"))
                    for w in WINDS
                    for h in HEADS
                ]
            )
        )
        for s in seeds
    ]
    out["pfl3_rate_odor_on_minus_off_by_seed"] = [
        round(
            float(
                np.mean(
                    [
                        rate(s, f"odor1_wind{w}_head{h}", f"PFL3_{sd}")
                        - rate(s, f"odor0_wind{w}_head{h}", f"PFL3_{sd}")
                        for w in WINDS
                        for h in HEADS
                        for sd in ("left", "right")
                    ]
                )
            ),
            2,
        )
        for s in seeds
    ]
    out["dna02_abs_LR_odor_on_minus_off_by_seed"] = [round(x, 1) for x in on_gate]
    wr = {}
    for name in ("EPG", "PFNa", "PFNp", "LNO", "Delta7"):
        wr[name] = {
            f"wind{w}": round(
                float(
                    np.mean(
                        [
                            rate(s, f"odor0_wind{w}_head0", f"{name}_{sd}")
                            - rate(s, "odor0_windNone_head0", f"{name}_{sd}")
                            for s in seeds
                            for sd in ("left", "right")
                        ]
                    )
                ),
                3,
            )
            for w in WINDS[1:]
        }
    out["wind_alone_change_in_compass_inputs_hz"] = wr
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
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
