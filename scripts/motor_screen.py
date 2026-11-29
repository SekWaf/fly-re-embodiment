#!/usr/bin/env python3
"""EXPLORATORY SCRATCH (runs/motor-screen): what does smell do to the walking command neurons, and
what does stimulating the Roadrunner pair (RRN = CB0257) do to descending neurons?

Not a pre-registered test: it only picks groups and numbers for the pre-registered ones
(runs/motor-speed/PLAN.md). Whole brain with the closed loop's brain edits (feed_closed_test settings),
open loop, no body.

    uv run --frozen python scripts/motor_screen.py --seed 1 --output runs/motor-screen/s1.json
"""

import argparse
import json
import sys
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
WALK_HZ, WALK_MV = 400.0, 2.0  # the walking-state stand-in of the loop (feed_closed_test)
ODOR_HZ = 100.0
WARM_S, MEASURE_S = 0.5, 1.0


def config(seed: int) -> dict:
    c = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    c.update(
        engine="fast",
        seed=seed,
        brain_balance=True,
        ipsi_boost=1.4,
        antennal_lobe="cut",
        receptor_factor=0.16,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        drop_one_sided=True,
    )
    return c


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--odor-hz", type=float, nargs="+", default=[ODOR_HZ])
    parser.add_argument("--skip-rrn", action="store_true")
    args = parser.parse_args()
    from fly_reembodiment import foraging
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.motor import motor_ids

    table = al.load_annotations(DATASET)
    ids = motor_ids(table)
    cfg = config(args.seed)
    brain, circuit = foraging.make_brain(cfg, DATASET)
    all_ids = list(brain.neuron_ids)
    pos = {x: i for i, x in enumerate(all_ids)}
    walk_ids = [
        i for g in ("DNa01", "DNa02", "P9", "oDN1") for s in ("left", "right") for i in ids[g][s]
    ]
    rrn = [i for s in ("left", "right") for i in ids["RRN"][s]]
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    descending = list(table.index[table.super_class == "descending"])
    out = {"seed": args.seed, "trials": {}}
    trials = {"walk": {}}
    for hz in args.odor_hz:
        trials["walk+smell" if hz == ODOR_HZ else f"walk+smell{hz:g}"] = dict.fromkeys(orn, hz)
    if not args.skip_rrn:
        for hz in (50.0, 100.0, 150.0):
            trials[f"walk+RRN{hz:g}"] = dict.fromkeys(rrn, hz)
    counts = {}
    # No reset between trials (reset() would undo the brain edits); each trial warms up first.
    brain.set_drive_weight(walk_ids, WALK_MV, label="walking state")
    for name, extra in trials.items():
        stim = dict.fromkeys(walk_ids, WALK_HZ) | extra
        brain.step(WARM_S, stim)
        brain.step(MEASURE_S, stim)
        counts[name] = brain.last_all_counts.astype(float) / MEASURE_S
        print(name, "done", flush=True)
    np.savez_compressed(args.output.with_suffix(".npz"), **counts)

    def hz(name, group):
        return {
            s: float(np.mean([counts[name][pos[i]] for i in ids[group][s]]))
            for s in ("left", "right")
        }

    for name in trials:
        out["trials"][name] = {
            g: hz(name, g) for g in ("DNa01", "DNa02", "P9", "oDN1", "DNg13", "RRN")
        }
    # Which descending neurons does RRN drive (over the walking-state baseline)?
    didx = np.array([pos[i] for i in descending])
    for name in [n for n in trials if n.startswith("walk+RRN")]:
        delta = counts[name][didx] - counts["walk"][didx]
        order = np.argsort(-delta)[:15]
        out[f"top_descending_{name}"] = [
            {
                "id": descending[k],
                "type": str(table.cell_type.get(descending[k])),
                "side": str(table.side.get(descending[k])),
                "delta_hz": float(delta[k]),
                "base_hz": float(counts["walk"][didx[k]]),
            }
            for k in order
        ]
    # Why does smell lower oDN1 and P9? Presynaptic neurons by signed rate change x synapses.
    rows = al.load_rows(DATASET)
    targets = [i for g in ("oDN1", "P9") for s in ("left", "right") for i in ids[g][s]]
    sub = rows[rows.post.isin(targets)].copy()
    sub["delta"] = [
        counts["walk+smell"][pos[p]] - counts["walk"][pos[p]] if p in pos else 0.0 for p in sub.pre
    ]
    sub["sign"] = np.where(sub.excitatory, 1.0, -1.0)
    sub["contribution"] = sub.sign * sub.synapses * sub.delta
    by_pre = sub.groupby("pre").agg(
        contribution=("contribution", "sum"), synapses=("synapses", "sum"), delta=("delta", "first")
    )
    by_pre["type"] = [str(table.cell_type.get(p)) for p in by_pre.index]
    by_pre["nt"] = [str(table.top_nt.get(p)) for p in by_pre.index]
    by_pre["flow"] = [str(table.flow.get(p)) for p in by_pre.index]
    top = by_pre.reindex(by_pre.contribution.abs().sort_values(ascending=False).index).head(25)
    out["smell_suppression_inputs"] = [
        {
            "id": i,
            **{
                k: (float(v) if isinstance(v, (int, float, np.floating)) else v)
                for k, v in r.items()
            },
        }
        for i, r in top.iterrows()
    ]
    out["smell_net_contribution_by_nt"] = {
        str(k): float(v) for k, v in by_pre.groupby("nt").contribution.sum().items()
    }
    args.output.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("wrote", args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
