#!/usr/bin/env python3
"""Whole brain, no body: does taste reach the feeding neuron MN9, does vision reach steering?

Drives the senses from configs/circuits/senses_v783.json with the same hand-made
encoders as the food scene, for each brain variant, and counts spikes of MN9 and
DNa01/DNa02. The eye input is a fixed standing view of the arena: band brightness
measured from FlyGym's eyes at the start pose (sky 1.0, middle 0.59, floor 0.19).

    uv run --frozen python scripts/senses_check.py --output runs/senses-check.json
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from fly_reembodiment.brain import FlyWireBrain
from fly_reembodiment.senses import ExtraSenses

ROOT = Path(__file__).resolve().parents[1]
STANDING_VIEW = [1.0, 0.59, 0.19]  # top, middle, bottom band brightness, both eyes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--dataset", type=Path, default=Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
    )
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--vision-rate-hz", type=float, default=50.0)
    parser.add_argument("--taste-rate-hz", type=float, default=100.0)
    parser.add_argument(
        "--smell-rate-hz",
        type=float,
        default=140.0,
        help="vinegar receptor rate, both antennae, in the 'smell +' conditions (near food)",
    )
    parser.add_argument(
        "--variants",
        nargs="+",
        default=["original", "balanced + 40%"],
        choices=["original", "balanced + 40%"],
    )
    parser.add_argument("--conditions", nargs="+", help="Subset of condition names")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    manifest = json.loads((ROOT / "configs/circuits/senses_v783.json").read_text("utf-8"))
    olf = json.loads((ROOT / "configs/circuits/olfactory_vinegar_v783.json").read_text("utf-8"))
    steering = olf["steering_ids"]
    readouts = manifest["feeding_ids"] + steering["left"] + steering["right"]
    senses = ExtraSenses(
        manifest,
        ("smell", "vision", "taste"),
        np.arange(3),  # one stand-in ommatidium per band
        args.vision_rate_hz,
        args.taste_rate_hz,
    )
    view = np.zeros((2, 3, 2))
    view[:, :, 0] = STANDING_VIEW
    vision = {k: v for k, v in senses.encode(view, eating=False).items() if v > 0}
    taste = {k: v for k, v in senses.encode(view, eating=True).items() if k not in vision}
    smell = dict.fromkeys(olf["input_ids"]["left"] + olf["input_ids"]["right"], args.smell_rate_hz)
    conditions = {
        "nothing": {},
        "taste": taste,
        "vision": vision,
        "vision + taste": vision | taste,
        "smell + taste": smell | taste,
        "smell + vision + taste": smell | vision | taste,
    }
    if args.conditions:
        conditions = {k: v for k, v in conditions.items() if k in args.conditions}

    from fly_reembodiment.brain.symmetry import bilateral_balance_factors, ipsilateral_orn_pairs

    brain = FlyWireBrain(args.dataset, readouts, seed=args.seeds[0])
    variants = args.variants
    factors, _ = bilateral_balance_factors(args.dataset)
    pairs = ipsilateral_orn_pairs(args.dataset)
    trials = []
    for variant in variants:
        for seed in args.seeds:
            for name, stimulus in conditions.items():
                brain.reset(seed=seed)
                if variant != "original":
                    brain.scale_all_weights(factors, label="bilateral type balance")
                    brain.scale_connections(pairs, 1.4, label="ORN ipsi boost")
                start = time.perf_counter()
                brain.step(args.duration, stimulus)
                counts = brain.last_spike_counts
                trial = {
                    "variant": variant,
                    "seed": seed,
                    "condition": name,
                    "inputs": len(stimulus),
                    "mn9_spikes": [counts[i] for i in manifest["feeding_ids"]],
                    "steering_left_spikes": sum(counts[i] for i in steering["left"]),
                    "steering_right_spikes": sum(counts[i] for i in steering["right"]),
                    "wall_s": time.perf_counter() - start,
                }
                trials.append(trial)
                print(json.dumps(trial), flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "duration_s": args.duration,
                "vision_rate_hz": args.vision_rate_hz,
                "taste_rate_hz": args.taste_rate_hz,
                "smell_rate_hz": args.smell_rate_hz,
                "standing_view": STANDING_VIEW,
                "feeding_ids": manifest["feeding_ids"],
                "trials": trials,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
