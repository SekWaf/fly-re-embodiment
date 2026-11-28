#!/usr/bin/env python3
"""Open-loop test: does taste on one side reach the steering neurons with its side?

Eon Systems' embodied fly (eon.systems/updates/embodied-brain-emulation, 2026-03-10)
navigates toward food with "invisible taste cues" sensed by taste neurons on the legs
and proboscis, and steers through DNa01/DNa02. This test drives one side's taste
neurons of a chosen FlyWire ``cell_sub_class`` (e.g. ``SA_VTV_pro_meso_meta``, taste
neurons ascending from the legs; ``sugar``, labellar sugar neurons) and counts spikes
in DNa01, DNa02, DNg97 (oDN1, forward walking) and MN9 (feeding).

    uv run --frozen python scripts/taste_side_test.py --subclass SA_VTV_pro_meso_meta \\
        --output runs/taste-side/leg
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

from fly_reembodiment.brain import FlyWireBrain
from fly_reembodiment.brain import antennal_lobe as al
from fly_reembodiment.brain.symmetry import bilateral_balance_factors, ipsilateral_orn_pairs

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
READOUT_TYPES = ("DNa01", "DNa02", "DNg97")
MN9 = "720575940660219265"  # Shiu et al. 2024 feeding motor neuron (senses_v783.json)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--subclass", nargs="+", required=True)
    parser.add_argument("--rate", type=float, default=100.0)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--balanced", action="store_true", help="balanced + 40% brain")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    table = al.load_annotations(DATASET)
    inputs = {
        side: sorted(table.index[table.cell_sub_class.isin(args.subclass) & (table.side == side)])
        for side in ("left", "right")
    }
    readouts = {
        f"{t} {s}": sorted(table.index[(table.cell_type == t) & (table.side == s)])
        for t in READOUT_TYPES
        for s in ("left", "right")
    }
    readouts["MN9"] = [MN9]
    ids = sorted({i for v in readouts.values() for i in v})
    brain = FlyWireBrain(DATASET, ids, seed=args.seeds[0])
    if args.balanced:
        balance, _ = bilateral_balance_factors(DATASET)
        pairs = ipsilateral_orn_pairs(DATASET)
    trials = []
    for side in ("left", "right"):
        for seed in args.seeds:
            brain.reset(seed=seed)
            if args.balanced:
                brain.scale_all_weights(balance, label="bilateral type balance")
                brain.scale_connections(pairs, 1.4, label="ORN ipsi boost")
            t0 = time.perf_counter()
            brain.step(args.duration, dict.fromkeys(inputs[side], args.rate))
            counts = brain.last_spike_counts
            named = {k: int(sum(counts[i] for i in v)) for k, v in readouts.items()}
            steer = sum(named[f"{t} left"] - named[f"{t} right"] for t in ("DNa01", "DNa02"))
            trials.append(
                {
                    "taste side": side,
                    "seed": seed,
                    "spikes": named,
                    "steering_difference": steer,
                    "wall_s": time.perf_counter() - t0,
                }
            )
            print(json.dumps(trials[-1]), flush=True)
    a = [t["steering_difference"] for t in trials if t["taste side"] == "left"]
    b = [t["steering_difference"] for t in trials if t["taste side"] == "right"]
    p = 1.0 if len(set(a + b)) == 1 else float(mannwhitneyu(a, b).pvalue)
    report = {
        "question": "Does one-sided taste reach DNa01/DNa02 with its side?",
        "subclass": args.subclass,
        "inputs_per_side": {s: len(v) for s, v in inputs.items()},
        "rate_hz": args.rate,
        "duration_s": args.duration,
        "balanced": args.balanced,
        "steering_difference": {
            "taste left": a,
            "taste right": b,
            "p_two_sided": p,
            "medians": [float(np.median(a)), float(np.median(b))],
        },
        "brain": brain.metadata,
        "trials": trials,
    }
    (args.output / "report.json").write_text(
        json.dumps(report, indent=1, default=str), encoding="utf-8", newline="\n"
    )
    print(json.dumps(report["steering_difference"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
