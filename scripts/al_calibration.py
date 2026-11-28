#!/usr/bin/env python3
"""Calibrate receptor synapse strength against measured relay-neuron responses.

In the balanced + 40% brain the DM1 relay neuron (projection neuron, PN) fires near
200 Hz at the weakest odor tested (docs/FOOD_SEEKING.md). Measured DM1 PNs respond in
a graded way: Olsen, Bhandawat & Wilson 2010 (Neuron 66:287, Fig. 1B, Eq. 1) fit
PN = Rmax * ORN^1.5 / (ORN^1.5 + sigma^1.5), baseline-subtracted rates over 500 ms of
odor; for DM1 the fit gives Rmax about 144 and sigma about 45 spikes/s (values from a
summary of the paper, consistent with the plotted curve).

This script multiplies every olfactory receptor neuron's (ORN_*) outgoing weights by a
factor k, drives the DM1 receptor neurons of both antennae at fixed rates (as with an
odor reaching the whole fly), and compares the DM1 PN rate with that curve. One
parameter, fitted to physiology of the same neurons, not to behaviour.

    uv run --frozen python scripts/al_calibration.py --k 0.02 0.04 --output runs/al-cal/k-a
"""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import FlyWireBrain
from fly_reembodiment.brain import antennal_lobe as al
from fly_reembodiment.brain.symmetry import (
    ANNOTATIONS,
    ANNOTATIONS_SHA256,
    bilateral_balance_factors,
    ipsilateral_orn_pairs,
)

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
DM1_FIT = {"rmax_hz": 144.0, "sigma_hz": 44.8, "exponent": 1.5}
READOUT_TYPES = ("DM1_lPN", "VA2_adPN", "DNa01", "DNa02")


def measured_dm1_pn(orn_hz: float) -> float:
    x = orn_hz ** DM1_FIT["exponent"]
    return DM1_FIT["rmax_hz"] * x / (x + DM1_FIT["sigma_hz"] ** DM1_FIT["exponent"])


def flip_signs(brain: FlyWireBrain, rows: np.ndarray) -> None:
    """Negate the weights of the given connection rows (exploratory; recorded in metadata)."""
    from fly_reembodiment.brain.adapter import _BRIAN_LOCK

    index = np.flatnonzero(rows)
    with _BRIAN_LOCK:
        brain._synapses.w[index] = -brain._synapses.w[index]
    brain.metadata.setdefault("scaled_connections", []).append(
        {"label": "local neuron re-sign by annotated transmitter", "rows": len(index)}
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--k", type=float, nargs="+", required=True)
    parser.add_argument("--rates", type=float, nargs="+", default=[10, 25, 50, 100])
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--ipsi-boost", type=float, default=1.4)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--al-feedback-scale",
        type=float,
        default=1.0,
        help="Multiply every excitatory connection from antennal-lobe local or relay "
        "neurons (ALLN, ALPN) onto antennal-lobe neurons, and receptor-to-receptor "
        "excitation, by this factor; feedforward receptor output and inhibition stay",
    )
    parser.add_argument(
        "--cut-al-recurrence",
        action="store_true",
        help="Diagnostic only, not a model proposal: same as --al-feedback-scale 0",
    )
    parser.add_argument(
        "--measured-al",
        action="store_true",
        help="Remove excitatory chemical connections that measurements say are not fast "
        "excitation (fly_reembodiment.brain.antennal_lobe.measured_exclusions): local to "
        "relay neurons, relay neurons of different glomeruli, and onto receptor terminals",
    )
    parser.add_argument(
        "--resign-local",
        action="store_true",
        help="Sensitivity test: give antennal-lobe local neurons (ALLN) the sign of their "
        "annotated transmitter (acetylcholine +, GABA and glutamate -) where the source "
        "matrix disagrees; other transmitters unchanged",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)

    if args.cut_al_recurrence:
        args.al_feedback_scale = 0.0
    digest = hashlib.sha256(ANNOTATIONS.read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    table = al.load_annotations(DATASET)
    all_ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    dm1_orns = sorted(table.index[table.cell_type == "ORN_DM1"])
    readouts = {
        f"{t} {s}": sorted(table.index[(table.cell_type == t) & (table.side == s)])
        for t in READOUT_TYPES
        for s in ("left", "right")
    }
    for c in ("ALPN", "ALLN"):
        readouts[f"all {c}"] = sorted(table.index[table.cell_class == c])
    rows = al.load_rows(DATASET)
    feedback = al.excitatory_feedback(rows, table)
    from_orn = al.from_receptors(rows, table)
    flip = al.resign_local(rows, table) if args.resign_local else np.zeros(len(rows), bool)
    exclusions = al.measured_exclusions(rows, table) if args.measured_al else {}
    excluded = np.logical_or.reduce([*exclusions.values(), np.zeros(len(rows), bool)])
    exclusion_report = {
        name: {"rows": int(m.sum()), "synapses": int(rows.synapses[m].sum())}
        for name, m in exclusions.items()
    }
    print(json.dumps({"measured_exclusions": exclusion_report}))
    print(
        json.dumps(
            {
                "al_feedback_rows": int(feedback.sum()),
                "resign_local_rows": int(flip.sum()),
                "dm1_orns": len(dm1_orns),
                "orn_rows": int(from_orn.sum()),
            }
        )
    )

    balance, balance_report = bilateral_balance_factors(DATASET)
    ipsi_pairs = ipsilateral_orn_pairs(DATASET)
    brain = FlyWireBrain(DATASET, all_ids, seed=args.seeds[0])
    trials = []
    for k in args.k:
        for rate in args.rates:
            for seed in args.seeds:
                brain.reset(seed=seed)
                brain.scale_all_weights(balance, label="bilateral type balance")
                brain.scale_connections(ipsi_pairs, args.ipsi_boost, label="ORN ipsi boost")
                brain.scale_all_weights(np.where(from_orn, k, 1.0), label=f"ORN output x{k}")
                if flip.any():
                    flip_signs(brain, flip)
                if args.al_feedback_scale != 1.0:
                    brain.scale_all_weights(
                        np.where(feedback, args.al_feedback_scale, 1.0),
                        label=f"AL excitatory feedback x{args.al_feedback_scale:g}",
                    )
                if excluded.any():
                    brain.scale_all_weights(
                        np.where(excluded, 0.0, 1.0), label="measured AL exclusions"
                    )
                t0 = time.perf_counter()
                brain.step(args.duration, dict.fromkeys(dm1_orns, rate))
                counts = pd.Series(brain.last_spike_counts)
                hz = {
                    name: float(counts[ids].sum()) / len(ids) / args.duration
                    for name, ids in readouts.items()
                }
                trial = {
                    "k": k,
                    "resign_local": bool(args.resign_local),
                    "al_feedback_scale": args.al_feedback_scale,
                    "cut_al_recurrence": args.al_feedback_scale == 0.0,
                    "measured_al": bool(args.measured_al),
                    "orn_hz": rate,
                    "seed": seed,
                    "wall_s": time.perf_counter() - t0,
                    "hz_per_neuron": hz,
                    "measured_dm1_pn_hz": measured_dm1_pn(rate),
                }
                trials.append(trial)
                print(
                    json.dumps(
                        {x: trial[x] for x in ("k", "orn_hz", "seed")}
                        | {
                            "DM1 PN L/R": [round(hz["DM1_lPN left"]), round(hz["DM1_lPN right"])],
                            "measured": round(trial["measured_dm1_pn_hz"]),
                            "DNa02 L/R": [round(hz["DNa02 left"]), round(hz["DNa02 right"])],
                        }
                    ),
                    flush=True,
                )
    report = {
        "question": "Which receptor synapse factor k makes DM1 PN responses match Olsen et al. 2010?",
        "target": DM1_FIT
        | {"source": "Olsen, Bhandawat & Wilson 2010, Neuron 66:287, Fig. 1B, Eq. 1"},
        "annotations_sha256": digest,
        "bilateral_balance": balance_report,
        "ipsi_boost": args.ipsi_boost,
        "resign_local_rows": int(flip.sum()),
        "al_feedback_rows": int(feedback.sum()),
        "measured_exclusions": exclusion_report,
        "duration_s": args.duration,
        "brain": brain.metadata,
        "trials": trials,
    }
    (args.output / "report.json").write_text(
        json.dumps(report, indent=1, default=str), encoding="utf-8", newline="\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
