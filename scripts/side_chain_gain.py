#!/usr/bin/env python3
"""Left/right contrast at each stage of the odor-side chain found by
``side_signal_paths.py`` (receptors -> M_l2PNl20 / CB0683 -> SIP022 -> AOTU019 ->
contralateral DNa02), for saved trials with odor on both antennae at different
left/right ratios. Contrast = (stronger side - weaker side) / (sum), where "stronger
side" is the side of the antenna with more odor; averaged over trials.

    uv run --frozen python scripts/side_chain_gain.py runs/olf-contrast/f-0.5 \
        runs/olf-contrast/f-0.8 runs/olf-contrast/f-0.95 runs/olf-trace/confirm/seeds-*/
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import antennal_lobe as al

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
CHAIN = ["M_l2PNl20", "CB0683", "LHPV10b1", "SIP022", "AOTU019", "DNa02", "DNa01"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0]
    table = al.load_annotations(DATASET).reindex(ids)
    vinegar = json.loads(Path("configs/circuits/olfactory_vinegar6_v783.json").read_text("utf-8"))
    index = {root: i for i, root in enumerate(ids)}
    groups = {
        ("receptors", side): [index[r] for r in vinegar["input_ids"][side]]
        for side in ("left", "right")
    }
    for cell in CHAIN:
        for side in ("left", "right"):
            groups[(cell, side)] = list(
                np.flatnonzero(
                    (table.cell_type.to_numpy() == cell) & (table.side.to_numpy() == side)
                )
            )
    results = {}
    for folder in args.folders:
        report = json.loads((folder / "report.json").read_text("utf-8"))
        counts = np.load(folder / "counts.npz")["counts"] / report["duration_s"]
        fraction = report.get("other_fraction") or 0.0
        name = f"{report['rate_hz']:.0f} Hz, other at {fraction:.2f}"
        rows = results.setdefault(name, {})
        for trial, info in zip(counts, report["trials"], strict=True):
            strong = info["antenna"]
            weak = "right" if strong == "left" else "left"
            for cell in ["receptors", *CHAIN]:
                a = trial[groups[(cell, strong)]].mean()
                b = trial[groups[(cell, weak)]].mean()
                rows.setdefault(cell, []).append(((a - b) / (a + b) if a + b > 0 else 0.0, a, b))
    print(f"{'':<22}" + "".join(f"{c:>16}" for c in ["receptors", *CHAIN]))
    summary = {}
    for name, rows in results.items():
        line = f"{name:<22}"
        summary[name] = {}
        for cell in ["receptors", *CHAIN]:
            values = np.array(rows[cell])
            c, a, b = values.mean(0)
            summary[name][cell] = {"contrast": c, "strong_hz": a, "weak_hz": b, "n": len(values)}
            line += f"  {c:+.2f} {a:5.1f}/{b:4.1f}"
        print(line)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
