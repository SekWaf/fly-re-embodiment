#!/usr/bin/env python3
"""Lean of the scene's steering neurons when both antennae smell the same.

Reads olfactory_trace.py runs made with ``--other-fraction 1.0`` and, per trial, sums the
spikes of the food scene's own steering neurons (the circuit manifest's DNa01+DNa02 IDs):
L (left) and R (right). Prints L, R per seed and the lean b = sum(L - R) / sum(L + R).

    uv run --frozen python scripts/steering_lean.py runs/olf-symmetric/r50 runs/olf-symmetric/r100
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
CIRCUIT = Path("configs/circuits/olfactory_vinegar6_v783.json")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args()
    steering = json.loads(CIRCUIT.read_text("utf-8"))["steering_ids"]
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    column = {i: k for k, i in enumerate(ids)}
    out = {}
    for run in args.runs:
        report = json.loads((run / "report.json").read_text("utf-8"))
        if report.get("other_fraction") != 1.0:
            raise ValueError(f"{run}: needs --other-fraction 1.0")
        counts = np.load(run / "counts.npz")["counts"]
        left = counts[:, [column[i] for i in steering["left"]]].sum(1)
        right = counts[:, [column[i] for i in steering["right"]]].sum(1)
        lean = float((left - right).sum() / max((left + right).sum(), 1))
        out[run.name] = {
            "rate_hz": report["rate_hz"],
            "seeds": [t["seed"] for t in report["trials"]],
            "left_spikes": left.tolist(),
            "right_spikes": right.tolist(),
            "trials_left_more": int((left > right).sum()),
            "lean": round(lean, 3),
        }
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
