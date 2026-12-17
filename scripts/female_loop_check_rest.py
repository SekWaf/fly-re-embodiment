"""Summarize saved counts for the loop and brake cells. No simulation."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from female_loop_check import FEMALE_PS196, MALE_PS196, TYPES, annotations, endpoints, match_cells

RUNS = Path("runs")


def read_arm(folder, arm):
    meta = json.loads((folder / "trials.json").read_bytes())
    rows = meta["rows"]
    selected = sorted((i for i, row in enumerate(rows) if row["arm"] == arm), key=lambda i: rows[i]["seed"])
    trials = [rows[i] for i in selected]
    seeds = [row["seed"] for row in trials]
    with np.load(folder / "all_counts.npz", allow_pickle=False) as saved:
        ids = pd.Index(saved["neuron_ids"].astype(str))
        counts = saved["counts"]
    if not ids.is_unique or counts.shape != (len(rows), len(ids)) or not seeds or len(set(seeds)) != len(seeds):
        raise ValueError(f"Invalid count or seed index in {folder}")
    return meta, trials, ids, counts[selected]


def arm_counts(folder, arm, cells):
    meta, trials, ids, counts = read_arm(folder, arm)
    sums = {}
    for key in sorted(set(cells.values())):
        matched = [cell_id for cell_id, label in cells.items() if label == key]
        columns = ids.get_indexer(matched)
        if (columns < 0).any():
            raise ValueError(f"Missing {key} from {folder}: {np.array(matched)[columns < 0]}")
        sums[key] = counts[:, columns].sum(axis=1)
    if arm == "none":
        for side, full_side in (("L", "left"), ("R", "right")):
            if sums["DNa02", side].tolist() != [row[f"DNa02_{full_side}"] for row in trials]:
                raise ValueError(f"DNa02 counts disagree with trial metadata in {folder}")
    elif any(meta["input_hz_sum"][arm].values()):
        raise ValueError(f"Wind drive is not zero in {folder} {arm}")
    return sums, meta, trials, ids, counts


def male_shards(name, arm, cells):
    summaries = [arm_counts(RUNS / name / f"w{worker}", arm, cells) for worker in (1, 2)]
    seeds = [row["seed"] for _, _, trials, _, _ in summaries for row in trials]
    if len(seeds) != len(set(seeds)):
        raise ValueError(f"Overlapping seeds in {name}")
    print(f"{name} {arm}: n={len(seeds)}, seeds {min(seeds)}-{max(seeds)}, "
          f"{summaries[0][1]['steps'] * summaries[0][1]['dt_s']:g} s, odor {summaries[0][1]['odor']}")
    return {key: np.concatenate([summary[0][key] for summary in summaries]) for key in summaries[0][0]}


def pool_ps196(data, subtypes):
    pooled = data.copy()
    for side in ("L", "R"):
        pooled["PS196", side] = sum(data[name, side] for name in subtypes)
    return pooled


def stats(values):
    if values is None:
        return "NA"
    return f"{values.mean():.2f}({values.std(ddof=1):.2f})"


def side_stats(data, name):
    return "/".join(stats(data.get((name, side))) for side in ("L", "R"))


def main():
    matches = match_cells(*annotations())
    female_cells = endpoints(matches, 1, split_ps196=True)
    male_cells = endpoints(matches, 0, split_ps196=True)
    low, high = [
        arm_counts(RUNS / "flywire-sides" / f"level-{level}", "none", female_cells)
        for level in ("0.044", "0.17")
    ]
    if ([row["seed"] for row in low[2]] != [row["seed"] for row in high[2]]
            or not low[3].equals(high[3]) or not np.array_equal(low[4], high[4])):
        raise ValueError("Female no-smell arms differ. Report each level separately.")
    female = pool_ps196(low[0], FEMALE_PS196)
    lean = pd.read_csv(RUNS / "female-lean" / "type_lr_none.csv").set_index("type")
    for side, full_side in (("L", "left"), ("R", "right")):
        if female["DNa02", side].mean() != lean.at["DNa02", full_side]:
            raise ValueError("DNa02 counts disagree with the female-lean summary")
    print(f"flywire-sides none: n={len(low[2])}, seeds {low[2][0]['seed']}-{low[2][-1]['seed']}, "
          f"{low[1]['steps'] * low[1]['dt_s']:g} s. The two levels have identical counts.")
    male_split = male_shards("walkmode-entry", "off|as_is", male_cells)
    male = pool_ps196(male_split, MALE_PS196)
    groups = male_shards("walkmode-groups", "off", male_cells)
    print(f"walkmode-groups PS322 L/R: {side_stats(groups, 'PS322')}\n")
    print("| Male type | Female L/R | Female L-R | Male L/R |")
    print("|---|---|---|---|")
    for name in TYPES:
        left, right = (female.get((name, side)) for side in ("L", "R"))
        delta = stats(left - right) if left is not None and right is not None else "NA"
        print(f"| {name} | {side_stats(female, name)} | {delta} | {side_stats(male, name)} |")

    for data, subtypes in ((low[0], FEMALE_PS196), (male_split, MALE_PS196)):
        for name in subtypes:
            print(f"{name} L/R: {side_stats(data, name)}")


if __name__ == "__main__":
    main()
