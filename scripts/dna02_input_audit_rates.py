#!/usr/bin/env python3
"""Summarize wind-off DNa02 partner firing from saved counts. No simulation."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from dna02_input_audit_graph import ANNOTATIONS, GROUPS, OUTPUT, node_ids_sha256, write_table


BASELINES = [("walkmode-groups", "off"), ("walkmode-silence", "off|none")]
SILENT_HZ = 0.5


def load_baseline(root, run, arm, graph):
    trials = {}
    for worker in ("w1", "w2"):
        folder = root / run / worker
        meta = json.loads((folder / "trials.json").read_bytes())
        if meta["manifest_sha256"] != graph["manifest_sha256"]:
            raise ValueError(f"{folder} used a different manifest")
        if any(meta["input_hz_sum"][arm].values()):
            raise ValueError(f"{folder} still has wind in arm {arm}")
        if meta.get("silence", {}).get("none"):
            raise ValueError(f"{folder} still silences cells in arm {arm}")
        duration = meta["steps"] * meta["dt_s"]
        settings = (duration, meta["drive_hz"], meta["odor"], meta["weights_sha256"])
        with np.load(folder / "all_counts.npz", allow_pickle=False) as data:
            ids = data["neuron_ids"].astype(str)
            counts = data["counts"]
        if counts.shape != (len(meta["rows"]), graph["nodes"]) or node_ids_sha256(ids) != graph["node_ids_sha256"]:
            raise ValueError(f"{folder} count axes do not match trials or graph")
        for row, spikes in zip(meta["rows"], counts, strict=True):
            if row["arm"] == arm:
                if row["seed"] in trials:
                    raise ValueError(f"{folder} contains duplicate baseline seed {row['seed']}")
                trials[row["seed"]] = (settings, spikes)
    if not trials or len({settings for settings, _ in trials.values()}) != 1:
        raise ValueError(f"Expected a common setup for {run} {arm}")
    seeds = sorted(trials)
    settings = trials[seeds[0]][0]
    spikes = pd.DataFrame([trials[seed][1] for seed in seeds], index=seeds, columns=ids)
    return settings, spikes


def rate_stats(edges, rates, weight_column):
    weights = edges.groupby("pre")[weight_column].agg(
        exc_weight=lambda s: s[s > 0].sum(),
        inh_weight=lambda s: s[s < 0].sum(),
    )
    cell_rates = rates.loc[:, weights.index]
    mean_by_seed = cell_rates.mean(axis=1)
    silent = cell_rates.mean(axis=0) < SILENT_HZ
    return {
        "cells": len(weights), "seeds": len(rates), "mean_hz": mean_by_seed.mean(),
        "seed_sd_hz": mean_by_seed.std(ddof=1), "min_seed_hz": mean_by_seed.min(),
        "max_seed_hz": mean_by_seed.max(), "silent_cells": int(silent.sum()),
        "exc_weight": weights.exc_weight.sum(), "inh_weight": weights.inh_weight.sum(),
        "exc_weight_from_silent": weights.loc[silent, "exc_weight"].sum(),
    }


def group_rates(edges, rates, weight_column):
    rows = []
    for side in ("left", "right", "both"):
        subset = edges if side == "both" else edges.loc[edges.target_side.eq(side)]
        for group in GROUPS:
            members = subset.loc[subset.group.eq(group)]
            if members.empty:
                stats = {"cells": 0, "seeds": len(rates), "silent_cells": 0,
                         "exc_weight": 0, "inh_weight": 0, "exc_weight_from_silent": 0}
            else:
                stats = rate_stats(members, rates, weight_column)
            rows.append({"target_side": side, "group": group, **stats})
    return pd.DataFrame(rows)


def audit(root, out):
    graph = json.loads((out / "graph.json").read_bytes())
    first, second = [load_baseline(root, run, arm, graph) for run, arm in BASELINES]
    settings, spikes = first
    duration, drive, odor, _ = settings
    if settings != second[0] or not spikes.equals(second[1]):
        raise ValueError("The two baseline archives differ in settings, seeds, or spike counts")
    print(f"Identical baselines for seeds {spikes.index.min()}–{spikes.index.max()} (n={len(spikes)}), "
          f"{duration:g} s, odor {odor:g}, DNa02 input {drive:g} Hz")

    rates = spikes / duration
    direct = pd.read_csv(out / "direct_cells.tsv", sep="\t", dtype={"pre": str, "post": str})
    paths = pd.read_csv(out / "two_hop_paths.tsv", sep="\t", dtype={"pre": str, "relay": str, "target": str})
    excluded = set(direct.post)
    direct = direct.loc[~direct.pre.isin(excluded)]
    paths = paths.loc[~paths.pre.isin(excluded) & ~paths.relay.isin(excluded)]

    direct_rates = group_rates(direct, rates, "weight")
    path_rates = group_rates(paths, rates, "product").rename(columns={
        "exc_weight": "positive_product", "inh_weight": "negative_product",
        "exc_weight_from_silent": "positive_product_from_silent",
    })
    write_table(direct_rates, out, "direct_group_rates.tsv")
    write_table(path_rates, out, "two_hop_group_rates.tsv")

    keys = ["target_side", "sign", *ANNOTATIONS, "rank_by_side_sign"]
    rows = [
        dict(zip(keys, key, strict=True), **rate_stats(edges, rates, "weight"))
        for key, edges in direct.groupby(keys, dropna=False)
    ]
    by_type = pd.DataFrame(rows).sort_values(["target_side", "sign", "rank_by_side_sign"])
    write_table(by_type, out, "direct_type_rates.tsv")

    cells = rates.loc[:, direct.pre.unique()]
    by_cell = pd.DataFrame({"pre": cells.columns, "mean_hz": cells.mean().to_numpy(),
                            "seed_sd_hz": cells.std(ddof=1).to_numpy()})
    write_table(direct[["pre", "post", "target_side", "type", "flywireType", "side", "weight"]].merge(
        by_cell, on="pre", validate="many_to_one"
    ), out, "direct_cell_rates.tsv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=Path("runs"))
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    audit(args.runs, args.out)


if __name__ == "__main__":
    main()
