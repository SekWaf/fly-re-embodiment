#!/usr/bin/env python3
"""Steering toward the stronger antenna, per saved ``olfactory_trace.py`` folder:
steering = (DNa01 + DNa02 left spikes) - (right spikes) per trial; Mann-Whitney p
between trials with the stronger odor on the left and on the right.

    uv run --frozen python scripts/side_sweep_summary.py runs/side-sweep/r*-f* \
        --output runs/side-sweep/summary.json
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
LEFT = ["720575940627787609", "720575940629327659"]  # DNa01, DNa02 left
RIGHT = ["720575940644438551", "720575940604737708"]  # DNa01, DNa02 right


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0]
    index = {root: i for i, root in enumerate(ids)}
    left, right = [index[r] for r in LEFT], [index[r] for r in RIGHT]
    summary = {}
    for folder in sorted(args.folders):
        report = json.loads((folder / "report.json").read_text("utf-8"))
        counts = np.load(folder / "counts.npz")["counts"]
        steer = counts[:, left].sum(1) - counts[:, right].sum(1)
        side = np.array([t["antenna"] for t in report["trials"]])
        a, b = steer[side == "left"], steer[side == "right"]
        p = float(mannwhitneyu(a, b, alternative="two-sided").pvalue)
        works = p < 0.05 and np.median(a) > np.median(b) and np.median(a) * np.median(b) <= 0
        summary[folder.name] = {
            "rate_hz": report["rate_hz"],
            "other_fraction": report["other_fraction"],
            "steer_stronger_left": a.tolist(),
            "steer_stronger_right": b.tolist(),
            "p": p,
            "works": bool(works),
            "dn_total_spikes_mean": float(counts[:, left + right].sum(1).mean()),
        }
        print(
            f"{folder.name:<12} R {report['rate_hz']:>4.0f} Hz  diff "
            f"{1 - report['other_fraction']:.0%}  left {a.tolist()}  right {b.tolist()}  "
            f"p {p:.3f}  {'WORKS' if works else ''}"
        )
    if args.output:
        args.output.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
