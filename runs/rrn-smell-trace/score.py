"""Score the registered smell-by-Roadrunner screen and silencing test."""

import argparse
import itertools
import math
from collections import defaultdict
from pathlib import Path
from zipfile import BadZipFile

import numpy as np
from run import (
    COMMAND,
    DOSES,
    DURATION,
    ODOR,
    RECEPTORS,
    RESULTS,
    RRN,
    SEEDS,
    SIDES,
    SMELLS,
    load_json,
    read_trial,
    sha256,
    trial_path,
    valid_type,
    write_json,
)

INVALID_DATA = (OSError, KeyError, TypeError, ValueError, BadZipFile)
SILENCE_SIDES = (*SIDES, "unknown")
ARM_SETTINGS = tuple(itertools.product(DOSES, SMELLS))
LIMITATIONS = (
    "Held still in the MaleCNS model, with development seeds. The assay cannot establish "
    "walking speed, steering, natural firing rates, or whether real flies use this mechanism."
)


def spread(values):
    values = np.asarray(values)
    return {"n": len(values), "mean": float(values.mean()), "sample_sd": float(values.std(ddof=1))}


def paired(values, seeds):
    return spread(values) | {
        "by_seed": {seed: float(value) for seed, value in zip(seeds, values, strict=True)},
        "positive": int(np.count_nonzero(values > 0)),
        "negative": int(np.count_nonzero(values < 0)),
    }


def replication(interaction, seeds, minimum_negative):
    stats = paired(interaction, seeds)
    return stats | {
        "pass": stats["negative"] >= minimum_negative and abs(stats["mean"]) > stats["sample_sd"]
    }


def contrasts(arms):
    r = arms[6, "none"] - arms[0, "none"]
    s = arms[0, "both"] - arms[0, "none"]
    d = arms[6, "both"] - arms[6, "none"]
    return {"R": r, "S": s, "D": d, "I": d - s}


def read_order(results):
    path = results / "cells.json"
    order = load_json(path)
    ids, groups = order["cell_ids"], order["groups"]
    positions = {cell: i for i, cell in enumerate(ids)}
    if not isinstance(ids, list) or not ids or len(ids) != len(positions):
        raise ValueError("cell order is empty or has duplicate IDs")
    for kind, sides in (COMMAND | {"RRN": RRN}).items():
        if groups[kind] != {side: [cell] for side, cell in sides.items()}:
            raise ValueError(f"wrong IDs for registered group {kind}")
    for side in SIDES:
        pooled = set(groups["ORN_DM1_VA2"][side])
        dm1, va2 = (set(groups[group][side]) for group in RECEPTORS)
        if dm1 & va2 or dm1 | va2 != pooled:
            raise ValueError(f"DM1 and VA2 on the {side} must partition the pooled receptor group")
        if not pooled <= set(groups["ORN"][side]):
            raise ValueError(f"DM1/VA2 on the {side} must be a subset of ORNs")
    if set(groups) != set(ODOR) | set(COMMAND) | {
        "RRN",
        "DNa02",
        "DNp09",
        "CL208",
        "CL209",
        "SMP459",
        "SMP460",
        "SMP461",
        "SMP467",
        "SMP468",
    }:
        raise ValueError("missing or unexpected groups in cell order")
    indices = {}
    for group, sides in groups.items():
        if set(sides) != set(SIDES):
            raise ValueError(f"missing side in group {group}")
        for side, group_ids in sides.items():
            if not group_ids or len(set(group_ids)) != len(group_ids):
                raise ValueError(f"empty or duplicate cell IDs: {group} {side}")
        indices[group] = {side: [positions[cell] for cell in sides[side]] for side in SIDES}
    return ids, groups, positions, indices, sha256(path)


def validate_groups(row, vector, groups, indices):
    spike_counts, odor = row["spike_counts"], row["odor_input_spikes"]
    if set(spike_counts) != groups.keys() - set(ODOR) or set(odor) != set(ODOR):
        raise ValueError("missing or unexpected trial spike-count groups")
    if row["cells"] != {group: ids for group, ids in groups.items() if group not in ODOR}:
        raise ValueError("trial group IDs differ from the saved cell order")
    for group, sides in (spike_counts | odor).items():
        if set(sides) != set(SIDES):
            raise ValueError(f"missing spike counts by side: {group}")
        for side in SIDES:
            count = sides[side]
            if type(count) is not int or count != int(vector[indices[group][side]].sum()):
                raise ValueError(f"{group} {side} spike count is invalid or differs from vector")
    for field in ("forward_drive_mean", "forward_drive_final"):
        value = row[field]
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"invalid {field}")


def validate_silencing(row, vector, roster, positions):
    ids = sorted((cell for cells in roster.values() for cell in cells), key=int)
    missing = bool(ids) and (bool(roster["left"]) != bool(roster["right"]))
    if (
        row["silenced_ids"] != ids
        or row["silenced_ids_by_side"] != roster
        or row["mirrored_missing"] is not missing
    ):
        raise ValueError("silencing IDs or sides differ from the registered type roster")
    if np.any(vector[[positions[cell] for cell in ids]]):
        raise ValueError("silenced cells emitted spikes")


def read_trials(results, stage, anatomy, arms, order):
    ids, groups, positions, indices, order_hash = order
    rows, vectors, errors = {}, {}, []
    for kind in arms:
        roster = (
            {side: [] for side in SILENCE_SIDES}
            if kind == "none"
            else anatomy["simulated_cells_by_candidate_type_and_side"][kind]
        )
        for hz, smell in ARM_SETTINGS:
            for seed in SEEDS[stage]:
                job = stage, kind, hz, smell, seed
                path = trial_path(results, *job)
                try:
                    row, vector = read_trial(path, *job, len(ids), order_hash)
                    validate_groups(row, vector, groups, indices)
                    validate_silencing(row, vector, roster, positions)
                    rows[kind, hz, smell, seed] = row
                    if stage == 1:
                        vectors[hz, smell, seed] = vector
                except INVALID_DATA as exc:
                    errors.append(f"{kind}/{path.name}: {exc}")
    return rows, vectors, errors


def input_spike_counts(rows, kind, seeds):
    return {
        (group, hz, smell, side): np.array(
            [rows[kind, hz, smell, seed][field][group][side] for seed in seeds]
        )
        for field, groups in (
            ("spike_counts", ("RRN",)),
            ("odor_input_spikes", ("ORN_DM1_VA2", *RECEPTORS)),
        )
        for group in groups
        for hz, smell in ARM_SETTINGS
        for side in SIDES
    }


def check_inputs(rows, stage, arms):
    seeds = SEEDS[stage]
    rrn_lo, rrn_hi, off_hi, odor_min = (150, 238, 15, 14) if stage == 1 else (113, 178, 11, 10)
    checks, errors = {}, []
    counts_by_arm = {kind: input_spike_counts(rows, kind, seeds) for kind in arms}
    for kind, counts in counts_by_arm.items():
        rrn, odor, receptors = {}, {}, {}
        for hz in DOSES:
            rrn[hz], odor[hz], receptors[hz] = {}, {}, {}
            for side in SIDES:
                off = counts["RRN", hz, "none", side]
                total = int(off.sum())
                rrn_pass = (rrn_lo <= total <= rrn_hi) if hz else (0 <= total <= off_hi)
                rrn[hz][side] = spread(off / DURATION) | {
                    "total_spikes": total,
                    "pass": rrn_pass,
                }
                differences = (
                    counts["ORN_DM1_VA2", hz, "both", side]
                    - counts["ORN_DM1_VA2", hz, "none", side]
                )
                stats = paired(differences, seeds)
                odor_pass = stats["positive"] >= odor_min and stats["mean"] > stats["sample_sd"]
                odor[hz][side] = stats | {"pass": odor_pass}
                receptors[hz][side] = {
                    group: paired(
                        counts[group, hz, "both", side] - counts[group, hz, "none", side], seeds
                    )
                    for group in RECEPTORS
                }
                if not rrn_pass:
                    errors.append(f"{kind} at {hz} Hz: RRN {side} no-smell input check failed")
                if not odor_pass:
                    errors.append(f"{kind} at {hz} Hz: DM1/VA2 {side} smell input check failed")
        checks[kind] = {
            "RRN_no_smell_hz_and_spike_totals": rrn,
            "DM1_VA2_both_minus_none_spikes": odor,
            "receptor_both_minus_none_spikes": receptors,
            "spike_counts_by_condition": {
                f"{hz}hz-{smell}": {
                    group: {
                        side: spread(counts[group, hz, smell, side])
                        | {"total_spikes": int(counts[group, hz, smell, side].sum())}
                        for side in SIDES
                    }
                    for group in ("RRN", *RECEPTORS)
                }
                for hz, smell in ARM_SETTINGS
            },
        }
        if stage == 2:
            row = rows[kind, 0, "none", seeds[0]]
            checks[kind]["silencing"] = {
                "ids_by_side": row["silenced_ids_by_side"],
                "mirrored_missing": row["mirrored_missing"],
                "n_trials_with_verified_zero_spikes": len(ARM_SETTINGS) * len(seeds),
            }
            if kind != "none":
                baseline = counts_by_arm["none"]
                checks[kind]["silencing"]["spike_count_changes_vs_none"] = {
                    f"{hz}hz-{smell}": {
                        group: {
                            side: paired(
                                counts[group, hz, smell, side] - baseline[group, hz, smell, side],
                                seeds,
                            )
                            for side in SIDES
                        }
                        for group in ("RRN", *RECEPTORS)
                    }
                    for hz, smell in ARM_SETTINGS
                }
    return {"pass": not errors, "arms": checks}, errors


def command_rates(rows, kind, seeds):
    return {
        (hz, smell): np.array(
            [
                sum(
                    rows[kind, hz, smell, seed]["spike_counts"][group][side]
                    for group in COMMAND
                    for side in SIDES
                )
                / (4 * DURATION)
                for seed in seeds
            ]
        )
        for hz, smell in ARM_SETTINGS
    }


def stage1_outputs(results, anatomy, rows, vectors, order):
    seeds = SEEDS[1]
    cells, _, positions, _, _ = order
    walk = contrasts(command_rates(rows, "none", seeds))
    replicate = replication(walk["I"], seeds, 12)
    arms = {
        (hz, smell): np.stack([vectors[hz, smell, seed] for seed in seeds]) / DURATION
        for hz, smell in ARM_SETTINGS
    }
    effects = contrasts(arms)
    stat_vectors = {
        name: {"mean_hz": values.mean(axis=0), "sample_sd_hz": values.std(axis=0, ddof=1)}
        for name, values in effects.items()
    }
    effect_path = results / "stage1" / "per-cell-effects.npz"
    pending = effect_path.with_name("per-cell-effects.tmp.npz")
    np.savez_compressed(
        pending,
        **{
            f"{effect}_{stat}": values
            for effect, summaries in stat_vectors.items()
            for stat, values in summaries.items()
        },
    )
    pending.replace(effect_path)

    relays = []
    for relay in anatomy["relays"]:
        i = positions[relay["id"]]
        relays.append(
            relay | {name: paired(values[:, i], seeds) for name, values in effects.items()}
        )
    m2 = [relay for relay in relays if relay["R"]["mean"] > 0 and relay["D"]["mean"] < 0]

    by_type, untyped = defaultdict(list), []
    d = effects["D"]
    for inhibitor in anatomy["inhibitory_cells"]:
        if inhibitor["transmitter"] not in {"gaba", "glutamate"}:
            continue
        i = positions[inhibitor["id"]]
        stats = paired(d[:, i], seeds)
        if stats["positive"] >= 13 and stats["mean"] > stats["sample_sd"]:
            hit = inhibitor | {
                "D": stats,
                "score": stats["mean"] * inhibitor["total_target_synapses"],
            }
            if hit["type"] is None:
                untyped.append(hit)
            else:
                by_type[hit["type"]].append(hit)
    ranked = sorted(
        (
            {
                "type": kind,
                "score": math.fsum(hit["score"] for hit in hits),
                "qualifying_cells": hits,
            }
            for kind, hits in by_type.items()
        ),
        key=lambda entry: (-entry["score"], entry["type"]),
    )
    status = "PASS" if replicate["pass"] else "FAIL"
    handoff = {
        "status": status,
        "replicated": replicate["pass"],
        "candidates": ranked[:3],
        "M2_relays": m2,
    }
    return {
        "status": status,
        "replication": replicate,
        "relays": relays,
        "M2_relays": m2,
        "M2_relay_interpretation": "Relay signs are descriptive.",
        "candidate_types_ranked": ranked,
        "untyped_candidate_cells": untyped,
        "per_cell_effects": {
            "file": effect_path.name,
            "order": "../cells.json",
            "n": len(seeds),
            "n_cells": len(cells),
        },
    }, handoff


def stage2_outputs(rows, arms):
    seeds = SEEDS[2]
    rates = {kind: command_rates(rows, kind, seeds) for kind in arms}
    effects = {kind: contrasts(by_arm) for kind, by_arm in rates.items()}
    baseline = effects["none"]["I"]
    replicate = replication(baseline, seeds, 9)
    result = {"baseline_replication": replicate}
    if not replicate["pass"]:
        return result | {
            "status": "INVALID",
            "errors": ["stage 2 baseline interaction did not replicate"],
        }

    groups = (*COMMAND, "DNa02")
    cell_rates = {
        kind: {
            (hz, smell): {
                (group, side): np.array(
                    [rows[kind, hz, smell, seed]["spike_counts"][group][side] for seed in seeds]
                )
                / DURATION
                for group in groups
                for side in SIDES
            }
            for hz, smell in ARM_SETTINGS
        }
        for kind in arms
    }
    cell_interactions = {
        kind: {
            cell: contrasts(
                {setting: by_cell[group, side] for setting, by_cell in conditions.items()}
            )["I"]
            for group, sides in COMMAND.items()
            for side, cell in sides.items()
        }
        for kind, conditions in cell_rates.items()
    }

    half = 0.5 * abs(replicate["mean"])
    candidates = {}
    for kind in arms[1:]:
        change = paired(effects[kind]["I"] - baseline, seeds)
        passed = (
            change["positive"] >= 10
            and change["mean"] > change["sample_sd"]
            and change["mean"] >= half
        )
        s = paired(effects[kind]["S"], seeds)
        interaction = paired(effects[kind]["I"], seeds)
        no_smell = {hz: spread(rates[kind][hz, "none"]) for hz in DOSES}
        warnings = []
        if s["n"] - s["positive"] >= 9:
            warnings.append("smell at 0 Hz RRN was nonpositive in at least 9 seeds")
        if any(stats["mean"] > 20 for stats in no_smell.values()):
            warnings.append("mean command rate exceeded 20 Hz in a no-smell arm")
        candidates[kind] = {
            "status": "PASS" if passed else "FAIL",
            "Delta_hz": change,
            "half_baseline_hz": half,
            "interaction_hz": interaction,
            "interaction_mean_sign_reversal": replicate["mean"] * interaction["mean"] < 0,
            "smell_at_RRN_off_hz": s,
            "smell_at_RRN_rest_hz": paired(effects[kind]["D"], seeds),
            "S_change_hz": paired(effects[kind]["S"] - effects["none"]["S"], seeds),
            "D_change_hz": paired(effects[kind]["D"] - effects["none"]["D"], seeds),
            "command_cell_interactions_hz": {
                cell: {
                    "I_none": paired(cell_interactions["none"][cell], seeds),
                    "I_k": paired(values, seeds),
                    "Delta_k": paired(values - cell_interactions["none"][cell], seeds),
                }
                for cell, values in cell_interactions[kind].items()
            },
            "no_smell_command_hz": no_smell,
            "broad_disinhibition": bool(warnings),
            "warnings": warnings,
        }

    descriptive = {
        kind: {
            f"{hz}hz-{smell}": {
                "cell_hz_by_side": {
                    group: {
                        side: spread(cell_rates[kind][hz, smell][group, side]) for side in SIDES
                    }
                    for group in groups
                },
                "decoded_forward_drive_trial_mean": spread(
                    [rows[kind, hz, smell, seed]["forward_drive_mean"] for seed in seeds]
                ),
            }
            for hz, smell in ARM_SETTINGS
        }
        for kind in arms
    }
    any_pass = any(candidate["status"] == "PASS" for candidate in candidates.values())
    return result | {
        "status": "PASS" if any_pass else "FAIL",
        "verdict": (
            "PASS means whole-type silencing shifted the signed four-cell interaction upward "
            "by at least half the baseline magnitude."
            if any_pass
            else "none of the screened types met the intervention criterion."
        ),
        "baseline_S_hz": paired(effects["none"]["S"], seeds),
        "baseline_D_hz": paired(effects["none"]["D"], seeds),
        "candidates": candidates,
        "numeric_passes_without_registered_warnings": [
            kind
            for kind, entry in candidates.items()
            if entry["status"] == "PASS" and not entry["warnings"]
        ],
        "broad_disinhibition_types": [
            kind for kind, entry in candidates.items() if entry["broad_disinhibition"]
        ],
        "descriptive": descriptive,
        "decoder_span_hz_hand_set": 25.0,
    }


def stage2_arms(results):
    handoff = load_json(results / "stage1" / "candidates.json")
    types = [entry["type"] for entry in handoff["candidates"]]
    if (
        len(types) > 3
        or any(not valid_type(kind) or kind == "none" for kind in types)
        or len(set(types)) != len(types)
    ):
        raise ValueError("invalid candidate type list")
    if handoff["status"] == "INVALID":
        raise ValueError("stage 1 was INVALID")
    if handoff["status"] not in {"PASS", "FAIL"} or handoff["replicated"] is not (
        handoff["status"] == "PASS"
    ):
        raise ValueError("invalid stage 1 replication status")
    if not handoff["replicated"] or not types:
        return ()
    return ("none", *types)


def score(results, stage):
    summary = {"stage": stage, "seeds": SEEDS[stage], "n_trials": 0, "limitations": LIMITATIONS}
    handoff = {"status": "INVALID", "replicated": False, "candidates": [], "M2_relays": []}
    try:
        arms = ("none",) if stage == 1 else stage2_arms(results)
        if not arms:
            return summary | {
                "status": "SKIPPED",
                "reason": "stage 1 did not replicate or nominated no type",
            }, None
        anatomy = load_json(results / "anatomy.json")
        order = read_order(results)
        rows, vectors, errors = read_trials(results, stage, anatomy, arms, order)
        summary |= {
            "n_trials": len(rows),
            "expected_trials": len(arms) * len(ARM_SETTINGS) * len(SEEDS[stage]),
        }
        if not errors:
            summary["input_check"], errors = check_inputs(rows, stage, arms)
        if not errors:
            if stage == 1:
                output, handoff = stage1_outputs(results, anatomy, rows, vectors, order)
                return summary | output, handoff
            return summary | stage2_outputs(rows, arms), None
    except INVALID_DATA as exc:
        errors = [str(exc)]
    return summary | {"status": "INVALID", "errors": errors}, handoff


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("stage1", "stage2"))
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument(
        "--arms", action="store_true", help="print stage 2 worker arms for the queue"
    )
    args = parser.parse_args(argv)
    if args.arms:
        if args.stage != "stage2":
            parser.error("--arms requires stage2")
        try:
            for kind in stage2_arms(args.results):
                print(kind)
        except INVALID_DATA as exc:
            parser.exit(2, f"INVALID: {exc}\n")
        return 0
    stage = int(args.stage[-1])
    result, handoff = score(args.results, stage)
    destination = args.results / args.stage
    write_json(destination / "score.json", result)
    if stage == 1:
        write_json(destination / "candidates.json", handoff)
    print(
        f"{args.stage} {result['status']} ({result['n_trials']} trials): {destination / 'score.json'}"
    )
    return 2 if result["status"] == "INVALID" else 0


if __name__ == "__main__":
    raise SystemExit(main())
