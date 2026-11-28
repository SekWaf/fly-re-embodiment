#!/usr/bin/env python3
"""Exploratory screen: drive each leg gustatory type (LgAG1-9) and read MN9 and the
descending neurons (runs/leg-taste-screen/PLAN.md).

    uv run --frozen python scripts/leg_taste_screen.py --output runs/leg-taste-screen
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
TABLE = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=[300, 301])
    parser.add_argument("--rate", type=float, default=100.0)
    parser.add_argument("--duration", type=float, default=1.0)
    parser.add_argument("--shuffled", action="store_true")
    args = parser.parse_args()
    from fly_reembodiment.brain.fast import FastBrain

    t = pd.read_csv(TABLE, sep="\t", dtype=str).drop_duplicates("root_id").set_index("root_id")
    legs = t[(t.super_class == "sensory_ascending") & (t.cell_class == "gustatory")]
    senses = json.loads(Path("configs/circuits/senses_v783.json").read_text("utf-8"))
    sources = {ty: sorted(g.index) for ty, g in legs.groupby("cell_type")}
    sources["labellar_sugar"] = list(senses["taste"]["sugar_ids"])
    mn9 = list(senses["feeding_ids"])
    brain = FastBrain(DATASET, mn9, seed=args.seeds[0], shuffled_seed=1 if args.shuffled else None)
    ids = list(brain.neuron_ids)
    counts, trials = [], []
    for seed in args.seeds:
        for name, src in [("baseline", [])] + list(sources.items()):
            brain.reset(seed=seed)
            brain.step(args.duration, dict.fromkeys(src, args.rate))
            counts.append(brain.last_all_counts.astype(np.int32))
            trials.append({"seed": seed, "source": name, "n_source": len(src)})
    out = args.output / ("shuffled" if args.shuffled else "original")
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out / "counts.npz", counts=np.array(counts), ids=np.array(ids, dtype=np.int64)
    )
    (out / "report.json").write_text(
        json.dumps(
            {
                "trials": trials,
                "rate_hz": args.rate,
                "duration_s": args.duration,
                "mn9": mn9,
                "shuffled": args.shuffled,
            },
            indent=1,
        ),
        "utf-8",
    )
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
