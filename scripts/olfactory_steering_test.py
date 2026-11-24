#!/usr/bin/env python3
"""Open-loop test: does one-sided food odor reach the steering neurons in the real wiring?

Drives the FlyWire v783 olfactory receptor neurons (ORNs) of the DM1 and VA2
glomeruli, which are required for attraction to vinegar (Semmelhack & Wang 2009,
doi:10.1038/nature07983), on the left antenna, the right antenna, both or neither.
It runs the whole 138,639-neuron LIF brain without a body and counts spikes in every
neuron, then reports the descending steering neurons DNa01/DNa02, the walking
neurons oDN1 (DNg97) and P9 (DNp09), and how far activity spreads by cell class.

The ORN "side" is the FlyWire annotation's side (the antennal nerve entered), taken
here as the antenna of origin. The Poisson rate is a hand-chosen stimulus, not a
measured odor response.

    uv run --frozen python scripts/olfactory_steering_test.py --output runs/olfaction-test
"""

import argparse
import json
import time
from pathlib import Path

import pandas as pd

from fly_reembodiment.brain import FlyWireBrain

ANNOTATIONS = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"
ANNOTATIONS_SHA256 = "b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd"
GLOMERULI = ("DM1", "VA2")
NAMED = ("DNa01", "DNa02", "DNg97", "DNp09", "DM1_lPN", "VA2_adPN")


def load_annotations(ids_in_brain: set[str]) -> pd.DataFrame:
    import hashlib

    digest = hashlib.sha256(ANNOTATIONS.read_bytes()).hexdigest()
    if digest != ANNOTATIONS_SHA256:
        raise ValueError(f"Annotation table hash mismatch: {digest}")
    table = pd.read_csv(ANNOTATIONS, sep="\t", dtype=str)
    return table[table.root_id.isin(ids_in_brain)].set_index("root_id")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--dataset", type=Path, default=Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
    )
    parser.add_argument("--rate-hz", type=float, default=150.0)
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument(
        "--ipsi-boost",
        type=float,
        default=1.0,
        help="Multiply every ORN's connections onto same-side neurons (Gaudry 2013: ~1.4)",
    )
    parser.add_argument(
        "--balance",
        action="store_true",
        help="Balance left/right inputs per cell type (fly_reembodiment.brain.symmetry)",
    )
    parser.add_argument(
        "--conditions",
        nargs="+",
        default=["no odor", "left antenna", "right antenna", "both antennae"],
    )
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=False)

    all_ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0]
    all_ids = all_ids.tolist()
    table = load_annotations(set(all_ids))
    orns = {
        side: sorted(
            table.index[
                table.cell_type.isin([f"ORN_{g}" for g in GLOMERULI]) & (table.side == side)
            ]
        )
        for side in ("left", "right")
    }
    named = {
        f"{t} {side}": sorted(table.index[(table.cell_type == t) & (table.side == side)])
        for t in NAMED
        for side in ("left", "right")
    }
    start = time.perf_counter()
    brain = FlyWireBrain(args.dataset, all_ids, seed=args.seeds[0])
    setup_s = time.perf_counter() - start
    balance, balance_report = None, None
    if args.balance:
        from fly_reembodiment.brain.symmetry import bilateral_balance_factors

        balance, balance_report = bilateral_balance_factors(args.dataset)
        print(json.dumps({"balance": balance_report}), flush=True)
    same_side_pairs = []
    if args.ipsi_boost != 1.0:
        # Every annotated ORN (all glomeruli) -> each postsynaptic partner on its own side.
        con = pd.read_parquet(
            args.dataset / "2025_Connectivity_783.parquet",
            columns=["Presynaptic_ID", "Postsynaptic_ID"],
        )
        con = con.astype(str)
        orn_side = table.side[table.cell_type.fillna("").str.startswith("ORN_")]
        orn_side = orn_side[orn_side.isin(["left", "right"])]
        con = con[con.Presynaptic_ID.isin(orn_side.index)]
        post_side = table.side.reindex(con.Postsynaptic_ID).to_numpy()
        same = post_side == orn_side.reindex(con.Presynaptic_ID).to_numpy()
        same_side_pairs = list(
            zip(con.Presynaptic_ID[same], con.Postsynaptic_ID[same], strict=True)
        )
        print(json.dumps({"ipsi_boost": args.ipsi_boost, "same_side_pairs": len(same_side_pairs)}))
    conditions = {
        "no odor": [],
        "left antenna": orns["left"],
        "right antenna": orns["right"],
        "both antennae": orns["left"] + orns["right"],
    }
    conditions = {k: v for k, v in conditions.items() if k in args.conditions}
    trials = []
    for seed in args.seeds:
        for name, stimulated in conditions.items():
            brain.reset(seed=seed)  # also clears any scaling, so re-apply it below
            if balance is not None:
                brain.scale_all_weights(balance, label="bilateral type balance")
            if same_side_pairs:
                brain.scale_connections(same_side_pairs, args.ipsi_boost, label="ORN ipsi boost")
            t0 = time.perf_counter()
            brain.step(args.duration, dict.fromkeys(stimulated, args.rate_hz))
            counts = pd.Series(brain.last_spike_counts)
            active = counts[counts > 0]
            by_class = (
                table.loc[table.index.intersection(active.index)]
                .assign(spikes=active)
                .groupby(["super_class", "cell_class", "side"], dropna=False)["spikes"]
                .agg(["count", "sum"])
                .reset_index()
                .fillna("na")
            )
            trial = {
                "seed": seed,
                "condition": name,
                "wall_s": time.perf_counter() - t0,
                "active_neurons": len(active),
                "total_spikes": int(active.sum()),
                "named_spikes": {k: int(counts[v].sum()) for k, v in named.items()},
                "active_by_class": by_class.sort_values("sum", ascending=False)
                .head(40)
                .to_dict("records"),
            }
            trials.append(trial)
            print(
                json.dumps(
                    {k: trial[k] for k in ("seed", "condition", "active_neurons", "named_spikes")}
                ),
                flush=True,
            )
    report = {
        "question": "Does one-sided DM1+VA2 ORN drive reach DNa01/DNa02 with a side bias?",
        "brain": brain.metadata | {"setup_wall_s": setup_s},
        "annotations": {"path": str(ANNOTATIONS), "sha256": ANNOTATIONS_SHA256},
        "glomeruli": GLOMERULI,
        "orn_counts": {k: len(v) for k, v in orns.items()},
        "orn_ids": orns,
        "named_ids": named,
        "rate_hz": args.rate_hz,
        "ipsi_boost": args.ipsi_boost,
        "bilateral_balance": balance_report,
        "ipsi_boost_source": "Gaudry et al., Nature 493 (2013), doi:10.1038/nature11747: ipsilateral ORN branch ~40% more release per spike",
        "duration_s": args.duration,
        "trials": trials,
    }
    (args.output / "report.json").write_text(
        json.dumps(report, indent=1, default=str), encoding="utf-8", newline="\n"
    )
    summary = pd.DataFrame(
        [{"seed": t["seed"], "condition": t["condition"], **t["named_spikes"]} for t in trials]
    )
    print(summary.groupby("condition", sort=False).mean(numeric_only=True).round(1).T.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
