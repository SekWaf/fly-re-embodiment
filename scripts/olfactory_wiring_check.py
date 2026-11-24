#!/usr/bin/env python3
"""Where do the left/right differences in the vinegar-odor pathway come from?

Reports, from the pinned FlyWire v783 data: (1) synapses from each antenna's DM1/VA2
receptor neurons onto the left and right DM1/VA2 projection neurons, raw and after
type-level bilateral balancing; (2) the crossing AOTU019 -> DNa02 connections; and
(3) with --brain, the signed input each DNa02 receives during 0.5 s of one-sided
odor on the whole LIF brain, split into excitation, inhibition and largest sources.

    uv run --frozen python scripts/olfactory_wiring_check.py --output runs/wiring.json --brain
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain.symmetry import ANNOTATIONS, bilateral_balance_factors

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
CIRCUIT = Path("configs/circuits/olfactory_vinegar_v783.json")
SIDES = ("left", "right")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--brain", action="store_true", help="Also run the 0.5 s brain test")
    args = parser.parse_args(argv)
    if args.output.exists():
        raise FileExistsError(args.output)

    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    idx = {v: i for i, v in enumerate(ids)}
    ann = pd.read_csv(ANNOTATIONS, sep="\t", dtype=str).set_index("root_id")
    circuit = json.loads(CIRCUIT.read_text(encoding="utf-8"))
    orn = circuit["input_ids"]
    con = pd.read_parquet(
        args.dataset / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity", "Excitatory"],
    )
    factors, balance_report = bilateral_balance_factors(args.dataset)
    con["balanced"] = con.Connectivity * factors

    def one(cell_type, side):
        return idx[ann.index[(ann.cell_type == cell_type) & (ann.side == side)][0]]

    def synapses(pre, post):
        rows = con.Presynaptic_Index.isin(pre) & (con.Postsynaptic_Index == post)
        return {
            "raw": int(con.Connectivity[rows].sum()),
            "balanced": round(float(con.balanced[rows].sum()), 1),
        }

    report = {"balance": balance_report, "relay_inputs": {}, "crossing_inhibition": {}}
    for cell_type in ("DM1_lPN", "VA2_adPN"):
        for side in SIDES:
            post = one(cell_type, side)
            all_inputs = int(con.Connectivity[con.Postsynaptic_Index == post].sum())
            report["relay_inputs"][f"{cell_type} {side}"] = {
                "all_input_synapses": all_inputs,
                **{
                    f"from {source}-antenna ORNs": synapses([idx[i] for i in orn[source]], post)
                    for source in SIDES
                },
            }
    for pre_side, post_side in (("left", "right"), ("right", "left")):
        report["crossing_inhibition"][f"AOTU019 {pre_side} -> DNa02 {post_side}"] = synapses(
            [one("AOTU019", pre_side)], one("DNa02", post_side)
        )

    if args.brain:
        from fly_reembodiment.brain import FlyWireBrain

        brain = FlyWireBrain(args.dataset, ids, seed=0)
        report["dna02_input_during_odor"] = {}
        for smell in SIDES:
            brain.reset(seed=0)
            brain.step(0.5, dict.fromkeys(orn[smell], 150.0))
            spikes = np.zeros(len(ids))
            counts = brain.last_spike_counts
            spikes[[idx[i] for i in counts]] = list(counts.values())
            for side in SIDES:
                dn = one("DNa02", side)
                inc = con[con.Postsynaptic_Index == dn]
                mv = spikes[inc.Presynaptic_Index] * inc.Connectivity * inc.Excitatory * 0.275
                sources = (
                    pd.DataFrame(
                        {
                            "source": [
                                f"{ann.cell_type.get(ids[i], 'untyped')} {ann.side.get(ids[i], 'na')}"
                                for i in inc.Presynaptic_Index
                            ],
                            "mV": mv.to_numpy(),
                        }
                    )
                    .groupby("source")["mV"]
                    .sum()
                )
                biggest = sources[sources != 0].sort_values(key=abs, ascending=False).head(5)
                report["dna02_input_during_odor"][f"{smell} smell -> DNa02 {side}"] = {
                    "spikes": int(counts[ids[dn]]),
                    "excitation_mV_summed": round(float(mv[mv > 0].sum()), 0),
                    "inhibition_mV_summed": round(float(-mv[mv < 0].sum()), 0),
                    "largest_sources_mV": biggest.round(0).to_dict(),
                }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
