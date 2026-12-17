#!/usr/bin/env python3
"""Verify the saved input checks before applying the preregistered yaw rule."""

import argparse
import json
import math
from pathlib import Path
from statistics import mean, stdev

from wind_still_run import (
    ACTIVE, BEARINGS, DT, JO_SIZES, ODORS, SEEDS, SHARDS, SIDES, STEPS,
    gain_argument, gains_for, validate_gains,
)

OPPOSITE = {"left": "right", "right": "left", "front": "rear", "rear": "front"}
DN_GROUPS = {f"{name}_{side}" for name in ("DNa01", "DNa02") for side in SIDES}


def spread(samples):
    return {"n": len(samples), "mean": mean(samples), "sd": stdev(samples)}


def exceeds_sd(result):
    return result["mean"] > result["sd"]


def load_rows(workers, gains):
    reference = workers[0]
    keys = ("manifest_sha256", "weights_sha256", "jo_ids", "orn_sizes", "dn_ids")
    ids = reference["jo_ids"]
    orn_sizes = reference["orn_sizes"]
    all_jo_ids = [cell for group in ids.values() for cell in group]
    if ({group: len(cells) for group, cells in ids.items()} != JO_SIZES or
        len(set(all_jo_ids)) != len(all_jo_ids) or set(orn_sizes) != set(SIDES) or
        any(type(size) is not int or size <= 0 for size in orn_sizes.values()) or
        set(reference["dn_ids"]) != DN_GROUPS or not all(reference["dn_ids"].values())):
        raise ValueError("invalid sensory or motor group metadata")
    all_rows = {}
    for shard, saved in zip(SHARDS, workers, strict=True):
        if (saved["worker"] != shard or tuple(saved["gains_hz"]) != gains or
            (saved["steps"], saved["dt_s"], saved["speed_m_s"]) != (STEPS, DT, 0.04) or
            any(saved[key] != reference[key] for key in keys)):
            raise ValueError(f"worker {shard} has incompatible parameters or provenance")
        expected = {(gain, seed, odor, wind) for gain in gains for seed in SHARDS[shard]
                    for odor in ODORS for wind in BEARINGS}
        for row in saved["rows"]:
            key = row["gain_hz"], row["seed"], row["odor"], row["wind"]
            if key not in expected:
                raise ValueError(f"unexpected or duplicate trial {key}")
            expected.remove(key)
            validate_input_row(row)
            all_rows[key] = row
        if expected:
            raise ValueError(f"worker {shard} is missing {len(expected)} trials")
        if tuple(row["gain_hz"] for row in saved["repeats"]) != gains:
            raise ValueError(f"worker {shard} is missing replicate records")
    return all_rows


def validate_input_row(row):
    spikes = row["spikes"]
    if (set(row["jo_cells"]) != set(JO_SIZES) or set(row["jo_hz"]) != set(JO_SIZES) or
        set(spikes) != set(JO_SIZES) | set(SIDES) | DN_GROUPS or
        any(type(value) is not int or value < 0 for value in spikes.values())):
        raise ValueError("invalid or missing count groups")
    for group, size in JO_SIZES.items():
        counts = row["jo_cells"][group]
        target = row["gain_hz"] / math.sqrt(2) if group in ACTIVE[row["wind"]] else 0.0
        if (len(counts) != size or any(type(n) is not int or n < 0 for n in counts) or
            sum(counts) != spikes[group] or
            not math.isclose(row["jo_hz"][group], target, rel_tol=1e-12)):
            raise ValueError(f"bad JO routing or counts in {group}")
    if set(row["orn_dose"]) != set(SIDES) or any(
        not math.isfinite(dose) or dose < 0 for dose in row["orn_dose"].values()
    ):
        raise ValueError("invalid ORN delivery")


def score(workers, gains):
    rows = load_rows(workers, gains)
    return {f"{gain:g}": score_gain(rows, workers, gain) for gain in gains}


def score_gain(rows, workers, gain):
    sizes = JO_SIZES | workers[0]["orn_sizes"]

    def arm(odor, wind):
        return [rows[gain, seed, odor, wind] for seed in SEEDS]

    def per_cell(row, group):
        return row["spikes"][group] / sizes[group]

    def pair(high, low, read):
        return spread([read(a) - read(b) for a, b in zip(high, low, strict=True)])

    inputs, checks = {}, {}
    for wind in BEARINGS:
        for odor in ODORS:
            trials = arm(odor, wind)
            inputs[f"{odor:g}/{wind}"] = {
                "totals": {g: spread([r["spikes"][g] for r in trials]) for g in sizes},
                "per_cell": {g: spread([per_cell(r, g) for r in trials]) for g in sizes},
                "jo_by_id": {
                    g: {str(cell): spread([r["jo_cells"][g][i] for r in trials])
                        for i, cell in enumerate(cells)}
                    for g, cells in workers[0]["jo_ids"].items()
                },
                "orn_dose_per_cell": {
                    s: spread([r["orn_dose"][s] / sizes[s] for r in trials]) for s in SIDES
                },
            }
            for group in ACTIVE[wind]:
                for control in ("off", OPPOSITE[wind]):
                    checks[f"JO {odor:g}/{wind}−{control}/{group}"] = pair(
                        trials, arm(odor, control), lambda r: per_cell(r, group))
        for side in SIDES:
            for label, read in (
                ("spikes", lambda r: per_cell(r, side)),
                ("drive", lambda r: r["orn_dose"][side] / sizes[side]),
            ):
                checks[f"ORN {label} {wind}/{side}"] = pair(
                    arm(ODORS[1], wind), arm(ODORS[0], wind), read)
    repeats_ok = all(next(r["identical"] for r in worker["repeats"] if r["gain_hz"] == gain) is True
                     for worker in workers)
    result = {"input_arms": inputs, "paired_input_checks": checks, "replicates_identical": repeats_ok}
    if not repeats_ok or not all(map(exceeds_sd, checks.values())):
        return result | {"status": "uninterpretable"}

    def yaw(trial):
        value = trial["yaw_deg_s"]
        if not math.isfinite(value):
            raise ValueError("nonfinite yaw")
        return value

    yaws = {f"{odor:g}/{wind}": spread([yaw(row) for row in arm(odor, wind)])
            for odor in ODORS for wind in BEARINGS}
    on, off = ODORS[1], ODORS[0]
    contrasts = {
        f"{odor:g}": [(yaw(left) - yaw(right)) / 2
                      for left, right in zip(arm(odor, "left"), arm(odor, "right"), strict=True)]
        for odor in ODORS
    }
    increase = spread([a - b for a, b in zip(contrasts[f"{on:g}"], contrasts[f"{off:g}"], strict=True)])
    left, right = yaws[f"{on:g}/left"], yaws[f"{on:g}/right"]
    criteria = {
        "left_positive_beyond_sd": exceeds_sd(left),
        "right_negative_beyond_sd": right["mean"] < -right["sd"],
        "odor_increase_beyond_paired_sd": exceeds_sd(increase),
    }
    return result | {
        "status": "pass" if all(criteria.values()) else "fail",
        "yaw_arms_deg_s": yaws, "yaw_criteria": criteria,
        "half_differences_deg_s": {key: spread(values) for key, values in contrasts.items()},
        "paired_odor_increase_deg_s": increase,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    gain_argument(parser)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    gains = gains_for(args)
    validate_gains(parser, gains)
    workers = [json.loads((args.run_dir / f"worker-{i}.json").read_text(encoding="utf-8"))
               for i in SHARDS]
    results = score(workers, gains)
    with (args.run_dir / "score.json").open("x", encoding="utf-8") as output:
        json.dump({"scores_by_gain_hz": results, "review_required": True,
                   "cell_counts": JO_SIZES | workers[0]["orn_sizes"],
                   "scope": "Held-still development assay. Walking and source finding remain untested."},
                  output, indent=2, allow_nan=False)
        output.write("\n")
    for gain, result in results.items():
        print(f"{gain} Hz: {result['status']} (mechanical score; independent review pending)")


if __name__ == "__main__":
    main()
