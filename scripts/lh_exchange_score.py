"""Score the complete held-still lateral-horn exchange plan."""

import argparse
import json
from pathlib import Path

import numpy as np

from lh_exchange_run import (
    ARMS, CONDITIONS, LEVEL, MANIFEST, NATIVE_WEIGHTS, SEEDS, SIDES,
    SOURCE_IDS, TARGET_IDS, targets,
)

DNa02_IDS = {"left": "523769", "right": "10360"}


def stats(values):
    return {"mean": float(np.mean(values)), "sd": float(np.std(values, ddof=1)), "n": len(values)}


def above_spread(values):
    summary = stats(values)
    return summary["mean"] > summary["sd"]


def read_condition(directory, condition):
    document = json.loads((directory / "trials.json").read_text(encoding="utf-8"))
    if (document["manifest"].replace("\\", "/") != MANIFEST
            or document["duration_s"] != 2.0 or document["replicate_identical"] is not True
            or document["silenced_types"] or document["scale_input"]):
        raise ValueError(f"{condition}: assay configuration or replicate check failed")
    rows = document["rows"]
    expected = [(LEVEL, seed, arm) for seed in SEEDS for arm in ARMS]
    if [(r["level"], r["seed"], r["arm"]) for r in rows] != expected:
        raise ValueError(f"{condition}: expected exactly the planned rows in order")
    wiring = json.loads((directory / "wiring.json").read_text(encoding="utf-8"))
    if wiring["condition"] != condition:
        raise ValueError(f"{condition}: saved wiring label differs")
    changes = targets(NATIVE_WEIGHTS, condition)
    for side, entry in wiring["sides"].items():
        if (entry["pre"] != [SOURCE_IDS[side]] * len(TARGET_IDS[side])
                or tuple(entry["post"]) != TARGET_IDS[side]
                or not np.allclose(entry["before_mV"], NATIVE_WEIGHTS[side])
                or not np.allclose(entry["after_mV"], changes[side])):
            raise ValueError(f"{condition}: {side} wiring differs from the plan")
    if set(wiring["sides"]) != set(SIDES):
        raise ValueError(f"{condition}: missing wiring for one side")
    receptors = np.array([[r[f"receptor_{side}"] for side in SIDES] for r in rows])
    if np.any(receptors < 0):
        raise ValueError(f"{condition}: negative receptor count")
    return rows, receptors.reshape(len(SEEDS), len(ARMS), len(SIDES))


def score_input(receptors):
    summary = {}
    valid = True
    native = receptors["native"]
    tolerance = 0.02 * native
    for condition, counts in receptors.items():
        details = {}
        air = counts[:, 0, :]
        if np.any(air <= 0):
            raise ValueError(f"{condition}: fractional increases need positive ORN air counts")
        fractional = (counts - air[:, None, :]) / air[:, None, :]
        for arm_index, arm in enumerate(ARMS):
            details[arm] = {
                side: {
                    "spikes": stats(counts[:, arm_index, side_index]),
                    "fractional_gain_from_air": stats(fractional[:, arm_index, side_index]),
                    "paired_spike_change_vs_native": stats(
                        counts[:, arm_index, side_index] - native[:, arm_index, side_index]
                    ),
                }
                for side_index, side in enumerate(SIDES)
            }
        unchanged = bool(np.all(np.abs(counts - native) <= tolerance))
        left_response = fractional[:, 1, 0]
        right_response = fractional[:, 2, 1]
        left_mirror = left_response - fractional[:, 1, 1]
        right_mirror = right_response - fractional[:, 2, 0]
        stimulated = all(above_spread(value) for value in (
            left_response, right_response, fractional[:, 3, 0], fractional[:, 3, 1],
            left_mirror, right_mirror,
        ))
        summary[condition] = {
            "arms": details,
            "left_mirrored_fractional_gain": stats(left_mirror),
            "right_mirrored_fractional_gain": stats(right_mirror),
            "within_two_percent_of_native": unchanged,
            "stimulus_arrival_and_mirroring": stimulated,
        }
        valid &= unchanged and stimulated
    return valid, summary


def read_outputs(directory, rows):
    with np.load(directory / "all_counts.npz", allow_pickle=False) as saved:
        ids, counts = saved["neuron_ids"], saved["counts"]
    if (ids.ndim != 1 or len(np.unique(ids)) != len(ids)
            or counts.shape != (len(rows), len(ids))
            or counts.dtype.kind not in "iu" or np.any(counts < 0)):
        raise ValueError(f"{directory}: invalid saved spike count matrix")
    readouts = {}
    for name, population in (
        ("DNa02", {side: (DNa02_IDS[side],) for side in SIDES}),
        ("LHPD2a1", TARGET_IDS),
    ):
        by_side = []
        for side in SIDES:
            mask = np.isin(ids, population[side])
            if int(mask.sum()) != len(population[side]):
                raise ValueError(f"{directory}: missing {side} {name} IDs")
            by_side.append(counts[:, mask].sum(axis=1))
        grouped = np.stack(by_side, axis=1)
        if name == "DNa02":
            reported = np.array([[r[f"DNa02_{side}"] for side in SIDES] for r in rows])
            if not np.array_equal(grouped, reported):
                raise ValueError(f"{directory}: saved and reported DNa02 disagree")
        readouts[name] = grouped.reshape(len(SEEDS), len(ARMS), len(SIDES))
    return ids, readouts


def primary(readouts):
    dn = readouts["DNa02"]
    lh = readouts["LHPD2a1"]
    interaction = lh[:, 3] - lh[:, 1] - lh[:, 2] + lh[:, 0]
    lean = dn[:, :, 0] - dn[:, :, 1]
    return {
        "lean": lean,
        "bilateral_total": dn[:, 3].sum(axis=1),
        "lh_interaction": interaction,
        "lh_interaction_l_minus_r": interaction[:, 0] - interaction[:, 1],
    }


def reversal(native, edited):
    change = stats(edited - native)
    base = stats(native)
    new = stats(edited)
    reverses = (
        base["mean"] > 0 > new["mean"]
        and -change["mean"] > max(change["sd"], base["sd"], new["sd"])
    )
    return {"paired_change": change, "reverses": reverses}


def score(directory):
    inputs = {condition: read_condition(directory / condition, condition) for condition in CONDITIONS}
    valid, input_summary = score_input({condition: item[1] for condition, item in inputs.items()})
    result = {"input": input_summary, "input_valid": valid}
    if not valid:
        return {**result, "decision": "invalid input"}

    raw = {}
    reference_ids = None
    for condition, (rows, _) in inputs.items():
        ids, raw[condition] = read_outputs(directory / condition, rows)
        if reference_ids is not None and not np.array_equal(ids, reference_ids):
            raise ValueError(f"{condition}: neuron order differs from native")
        reference_ids = ids
    metrics = {condition: primary(values) for condition, values in raw.items()}
    native = metrics["native"]
    summaries = {}
    for condition, values in metrics.items():
        lean = values["lean"]
        interaction = values["lh_interaction"]
        mirror = lean[:, 1] - lean[:, 2]
        total_floor = values["bilateral_total"] - 0.5 * native["bilateral_total"]
        summaries[condition] = {
            "spikes_by_arm_and_side": {
                name: {
                    arm: {side: stats(spikes[:, arm_index, side_index])
                          for side_index, side in enumerate(SIDES)}
                    for arm_index, arm in enumerate(ARMS)
                }
                for name, spikes in raw[condition].items()
            },
            "DNa02_lean_by_arm": {arm: stats(lean[:, j]) for j, arm in enumerate(ARMS)},
            "DNa02_mirrored_contrast": stats(mirror),
            # Amendment 1 (orchestrator, before running): native's weak-level mirrored contrast is
            # itself within its spread, so "preserved" means not lost relative to native: the paired
            # change in the mirrored contrast versus native is not below minus its own sample SD.
            "DNa02_mirrored_contrast_change_vs_native": stats(mirror - (native["lean"][:, 1] - native["lean"][:, 2])),
            "DNa02_native_direction_resolved": bool(
                lean[:, 1].mean() > 0 > lean[:, 2].mean() and above_spread(mirror)
            ),
            "DNa02_unilateral_direction_preserved": bool(
                (lambda d: d.mean() >= -d.std(ddof=1))(mirror - (native["lean"][:, 1] - native["lean"][:, 2]))
            ),
            "DNa02_bilateral_total": stats(values["bilateral_total"]),
            "DNa02_bilateral_total_minus_half_native": stats(total_floor),
            "DNa02_bilateral_total_preserved": bool(
                native["bilateral_total"].mean() > 0 and total_floor.mean() >= 0
            ),
            "LHPD2a1_interaction": {side: stats(interaction[:, j]) for j, side in enumerate(SIDES)},
            "LHPD2a1_interaction_l_minus_r": stats(values["lh_interaction_l_minus_r"]),
            "DNa02_bilateral_lean_reversal": reversal(native["lean"][:, 3], lean[:, 3]),
            "LHPD2a1_interaction_reversal": reversal(
                native["lh_interaction_l_minus_r"], values["lh_interaction_l_minus_r"]
            ),
        }

    sham, exchange = summaries["sham"], summaries["exchange"]
    dn_key, lh_key = "DNa02_bilateral_lean_reversal", "LHPD2a1_interaction_reversal"
    failed_controls = [
        f"{condition}: {control}"
        for condition, summary in summaries.items()
        for control in ("DNa02_unilateral_direction_preserved", "DNa02_bilateral_total_preserved")
        if not summary[control]
    ]
    failed_controls.extend(f"sham: {key}" for key in (dn_key, lh_key) if sham[key]["reverses"])
    if failed_controls:
        decision = "failed controls"
    elif exchange[dn_key]["reverses"] and exchange[lh_key]["reverses"]:
        decision = "pass pending independent review"
    elif exchange[lh_key]["reverses"]:
        decision = "look downstream"
    else:
        decision = "failed reversal prediction"
    return {**result, "outputs": summaries, "failed_controls": failed_controls, "decision": decision}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="directory holding native, exchange and sham")
    args = parser.parse_args()
    print(json.dumps(score(args.directory), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

