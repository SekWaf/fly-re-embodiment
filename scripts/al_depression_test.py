#!/usr/bin/env python3
"""Does measured receptor-synapse fatigue make the smell relay graded and sided?

The walking runs' brain (bilateral balance, 40% ipsilateral release, one-sided groups
removed) is built exactly as the food scene builds it (foraging.make_steering), from a model
variant name. On top, optionally: short-term depression of every olfactory receptor neuron's
(ORN) output synapses (``--depression U TAU``) and spontaneous firing of all ORNs
(``--spontaneous HZ``), both from measurements (runs/al-depression/PLAN.md).

Two tests per seed, each from the same rested model state (no activity carried over):
  graded: DM1 ORNs of both antennae at 10, 25, 50, 100 Hz above the spontaneous rate;
          read the DM1 and (unstimulated) VA2 projection neurons (PNs).
  side:   the six vinegar glomeruli's ORNs of ONE antenna at 50 Hz above spontaneous;
          read the PNs of those glomeruli on each brain side, and DNa01/DNa02 L and R.
Every trial also has a no-odor baseline (spontaneous only), and saves all spike counts.

    uv run --frozen python scripts/al_depression_test.py --variant source --depression 0.5 0.5 \
        --spontaneous 8 --output runs/al-depression/source-std
"""

import argparse
import json
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
VINEGAR = ("DM1", "DM4", "DP1m", "DM2", "VA2", "VM2")


def build(variant: str, seed: int):
    from fly_reembodiment import foraging

    config = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    config.update(
        steering="brain",
        engine="fast",
        seed=seed,
        brain_balance=True,
        ipsi_boost=1.4,
        drop_one_sided=True,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
    )
    if variant == "cut":  # the walking runs' hand-made antennal lobe (docs/FOOD_SEEKING.md)
        config.update(antennal_lobe="cut", receptor_factor=0.16)
    elif variant != "source":
        raise SystemExit("variant must be source or cut")
    steering, _ = foraging.make_steering(config, DATASET)
    return steering.brain


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--variant", choices=["source", "cut"], required=True)
    parser.add_argument("--depression", type=float, nargs=2, metavar=("U", "TAU_S"))
    parser.add_argument("--spontaneous", type=float, default=0.0, help="ORN rate, Hz")
    parser.add_argument("--seeds", type=int, nargs="+", default=[400, 401])
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--warmup", type=float, default=3.0, help="spontaneous-only seconds first")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(DATASET)
    ct = table.cell_type.fillna("")
    orns = list(table.index[ct.str.startswith("ORN_")])
    brain = build(args.variant, args.seeds[0])
    sim = set(brain.neuron_ids)
    orns = [i for i in orns if i in sim]

    def ids(types, side=None, prefix=True):
        hit = ct.str.startswith(tuple(types)) if prefix else ct.isin(types)
        if side:
            hit &= table.side == side
        return [i for i in table.index[hit] if i in sim]

    groups = {}
    for side, s in (("left", "L"), ("right", "R")):
        groups[f"DM1_PN_{s}"] = ids(["DM1_lPN"], side, prefix=False)
        groups[f"VA2_PN_{s}"] = ids(["VA2_adPN"], side, prefix=False)
        groups[f"vinegar_PN_{s}"] = [
            i for g in VINEGAR for i in ids([f"{g}_"], side) if "PN" in ct[i]
        ]
        for dn in ("DNa01", "DNa02"):
            groups[f"{dn}_{s}"] = ids([dn], side, prefix=False)
    orn_of = {g: ids([f"ORN_{g}"]) for g in VINEGAR}
    orn_side = {
        side: [i for g in VINEGAR for i in orn_of[g] if table.side[i] == side]
        for side in ("left", "right")
    }
    base = dict.fromkeys(orns, args.spontaneous) if args.spontaneous > 0 else {}

    trials = [("baseline", {})]
    for r in (10, 25, 50, 100):
        trials.append((f"dm1_{r}", dict.fromkeys(orn_of["DM1"], args.spontaneous + r)))
    for side in ("left", "right"):
        trials.append((f"antenna_{side}", dict.fromkeys(orn_side[side], args.spontaneous + 50)))
    pos = {x: i for i, x in enumerate(brain.neuron_ids)}
    results, counts = [], []
    from fly_reembodiment.brain.fast import _seed

    if args.depression:
        brain.set_depression(orns, *args.depression, label="ORN output depression")
    built = brain.get_state()
    for seed in args.seeds:
        # Warm-up: spontaneous firing only, so synapses start at their resting depression.
        brain.set_state(built)
        _seed(seed)
        if args.warmup > 0:
            brain.step(args.warmup, base)
        warmed = brain.get_state()
        for name, odor in trials:
            brain.set_state(warmed)  # every trial starts from the same warmed state
            brain.step(args.duration, base | odor)
            c = brain.last_all_counts.copy()
            counts.append(c.astype(np.int32))
            rates = {
                g: float(c[[pos[i] for i in members]].mean() / args.duration) if members else None
                for g, members in groups.items()
            }
            results.append({"seed": seed, "trial": name, "rates_hz": rates})
            print(
                seed, name, {k: round(v, 1) for k, v in rates.items() if v is not None}, flush=True
            )
    args.output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.array(counts))
    report = {
        "variant": args.variant,
        "depression": args.depression,
        "spontaneous_hz": args.spontaneous,
        "duration_s": args.duration,
        "warmup_s": args.warmup,
        "seeds": args.seeds,
        "group_sizes": {g: len(m) for g, m in groups.items()},
        "orn_count": len(orns),
        "results": results,
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
