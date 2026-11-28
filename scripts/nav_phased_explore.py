#!/usr/bin/env python3
"""Exploratory read of runs/nav-phased after the pre-set judgement (written after looking).

    uv run --frozen python scripts/nav_phased_explore.py --root ".../runs/nav-phased"

1. Peak position: does PFL3 right peak near heading = goal + 67.5 deg and PFL3 left near goal - 67.5
   (the PLAN's prediction, Westeinde et al. 2024), per seed (argmax within 45 deg of the target)?
2. Heading-dependent part of the DNa02 left-minus-right: PFL3's contribution (original minus
   PFL3-silenced, same seed, conjunction part) with its mean over headings removed (the model's
   constant left-right lean), correlated with sin(heading - goal), per seed.
3. Size: PFL3 heading modulation (max - min over headings) against its goal-alone rate.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
SETS = ("FC2", "hDeltaAIM", "hDeltaC")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--dataset", type=Path, default=DATASET)
    args = ap.parse_args()
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(args.dataset)
    ct = table.cell_type.fillna("")
    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}
    idx = {
        f"{ty}_{s}": np.array([pos[x] for x in table.index[(ct == ty) & (table.side == s)]])
        for ty in ("PFL3", "DNa02")
        for s in ("left", "right")
    }
    data = {}
    for f in sorted(args.root.glob("*/report.json")):
        rep = json.loads(f.read_text("utf-8"))
        c = np.load(f.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(rep["condition"], t["seed"], t["trial"])] = row / rep["duration_s"]
    seeds = sorted({k[1] for k in data})

    def r(cond, s, trial, grp):
        return float(data[(cond, s, trial)][idx[grp]].mean())

    def d02(cond, s, trial):
        return r(cond, s, trial, "DNa02_left") - r(cond, s, trial, "DNa02_right")

    heads = np.arange(8) * 45.0
    out = {}
    for name in SETS:
        for gd in (0, 180):
            tag = f"{name}@{gd}"
            res = {}
            for side, target in (("right", gd + 67.5), ("left", gd - 67.5)):
                hits = 0
                for s in seeds:
                    rates = [r("original", s, f"H{h}+{tag}", f"PFL3_{side}") for h in range(8)]
                    if max(rates) <= 0:
                        continue
                    d = np.abs(((heads[int(np.argmax(rates))] - target) + 180) % 360 - 180)
                    hits += int(d <= 45)
                res[f"pfl3_{side}_argmax_within_45deg_of_target_seeds"] = hits
            sinp = np.sin(np.radians(heads - gd))
            corr = []
            for s in seeds:
                v = np.array(
                    [
                        (d02("original", s, f"H{h}+{tag}") - d02("original", s, f"H{h}"))
                        - (d02("pfl3off", s, f"H{h}+{tag}") - d02("pfl3off", s, f"H{h}"))
                        for h in range(8)
                    ]
                )
                v = v - v.mean()
                corr.append(float(np.corrcoef(v, sinp)[0, 1]) if v.std() > 0 else 0.0)
            res["pfl3_part_of_dna02_LminusR_corr_with_sin_by_seed"] = [round(x, 2) for x in corr]
            res["seeds_corr_positive"] = int(sum(x > 0 for x in corr))
            alone = np.mean(
                [
                    (
                        r("original", s, f"G_{tag}", "PFL3_left")
                        + r("original", s, f"G_{tag}", "PFL3_right")
                    )
                    / 2
                    for s in seeds
                ]
            )
            both = np.array(
                [
                    [
                        (
                            r("original", s, f"H{h}+{tag}", "PFL3_left")
                            + r("original", s, f"H{h}+{tag}", "PFL3_right")
                        )
                        / 2
                        for h in range(8)
                    ]
                    for s in seeds
                ]
            ).mean(0)
            res["pfl3_goal_alone_hz"] = round(float(alone), 2)
            res["pfl3_with_bump_hz_min_max"] = [
                round(float(both.min()), 2),
                round(float(both.max()), 2),
            ]
            out[tag] = res
    (args.root / "explore.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
