"""Run the held-still assay with a single lateral-horn wiring condition."""

import argparse
import ctypes
import json
import sys
from pathlib import Path

import numpy as np

CONDITIONS = ("native", "exchange", "sham")
SIDES = ("left", "right")
LEVEL = 0.044
SEEDS = tuple(range(113, 121))
ARMS = ("none", "left", "right", "both")
MANIFEST = "runs/hungry-pilot/active-24001/manifest.json"
SOURCE_IDS = {"left": "519692", "right": "11341"}
TARGET_IDS = {
    "left": ("24969", "48739", "518919", "520759"),
    "right": ("25229", "31297", "33779", "43179", "53321"),
}
NATIVE_WEIGHTS = {
    "left": 0.275 * np.array([61, 49, 51, 20]),
    "right": 0.275 * np.array([92, 70, 51, 24, 61]),
}


def lower_priority():
    """Set BelowNormal on this Windows worker before building a brain."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000):
        raise ctypes.WinError(ctypes.get_last_error())


def targets(weights, condition):
    """Return the new positive inhibitory magnitudes for each side."""
    totals = {side: weights[side].sum() for side in SIDES}
    distance = abs(totals["right"] - totals["left"])
    if totals["right"] <= totals["left"]:
        raise ValueError(f"Expected stronger native right input, got {totals}")
    changed = {}
    for side, other in (SIDES, SIDES[::-1]):
        old = weights[side]
        if len(old) < 2 or np.any(old <= 0):
            raise ValueError(f"Expected multiple inhibitory rows on the {side}")
        if condition == "native":
            new = old.copy()
        elif condition == "exchange":
            new = old * (totals[other] / totals[side])
        else:
            # Move half the exchange L1 distance from the strongest edge into
            # all the other edges. The caller orders the rows by target ID.
            donor = int(np.argmax(old))
            new = old + distance / (2 * (len(old) - 1))
            new[donor] = old[donor] - distance / 2
        expected_total = totals[other] if condition == "exchange" else totals[side]
        expected_l1 = 0.0 if condition == "native" else distance
        expected_rows = 0 if condition == "native" else len(old)
        if (np.any(new <= 0) or not np.isclose(new.sum(), expected_total)
                or not np.isclose(np.abs(new - old).sum(), expected_l1)
                or np.count_nonzero(new != old) != expected_rows):
            raise ValueError(f"Invalid {condition} edit on the {side}")
        changed[side] = new
    return changed


def edit_lateral_horn(brain, table, condition):
    kind = table.type
    side_label = table.side
    rows = {}
    weights = {}
    for side in SIDES:
        source = np.flatnonzero((kind == "LHCENT2") & (side_label == side))
        destination = np.flatnonzero((kind == "LHPD2a1") & (side_label == side))
        if len(source) != 1 or len(destination) != {"left": 4, "right": 5}[side]:
            raise ValueError(f"Unexpected LHCENT2 or LHPD2a1 population on the {side}")
        outgoing = np.flatnonzero(brain._pre == source[0])
        selected = outgoing[np.isin(brain._post[outgoing], destination)]
        post_ids = np.array([int(brain.neuron_ids[i]) for i in brain._post[selected]])
        rows[side] = selected[np.argsort(post_ids)]
        if set(brain._post[selected]) != set(destination) or len(selected) != len(destination):
            raise ValueError(f"Unexpected ipsilateral edge set on the {side}")
        weights[side] = -brain._w[rows[side]]
        if (str(brain.neuron_ids[source[0]]) != SOURCE_IDS[side]
                or tuple(map(str, sorted(post_ids))) != TARGET_IDS[side]
                or not np.allclose(weights[side], NATIVE_WEIGHTS[side])):
            raise ValueError(f"Native {side} projection differs from the plan")

    new_weights = targets(weights, condition)
    if condition != "native":
        indices = np.concatenate([rows[side] for side in SIDES])
        factors = np.concatenate([new_weights[side] / weights[side] for side in SIDES])
        order = np.argsort(indices)
        brain.scale_weight_rows(indices[order], factors[order], label=f"LHCENT2 {condition}")

    report = {}
    for side in SIDES:
        selected = rows[side]
        actual = -brain._w[selected]
        if not np.allclose(actual, new_weights[side]):
            raise ValueError(f"Loaded {side} weights do not match the planned edit")
        report[side] = {
            "pre": [str(brain.neuron_ids[i]) for i in brain._pre[selected]],
            "post": [str(brain.neuron_ids[i]) for i in brain._post[selected]],
            "before_mV": weights[side].tolist(),
            "after_mV": actual.tolist(),
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--condition", required=True, choices=CONDITIONS)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--smoke", action="store_true", help="0.2 s, seed 89, both; skip replay")
    args = parser.parse_args()
    if sys.platform == "win32":
        lower_priority()

    from fly_reembodiment import foraging, slots
    from lean_audit_run import extended_table
    import still_fly_smell_sides as assay

    slots.STAGGER_S = 120.0
    make_brain = foraging.make_brain
    report = {}

    def diagnostic_brain(config, dataset, extra_readouts=()):
        brain, circuit = make_brain(config, dataset, extra_readouts)
        if "9000527409" not in brain._index:
            raise ValueError("Expected the native mirrored right CB0683")
        report.update(edit_lateral_horn(brain, extended_table(brain, dataset), args.condition))
        print("DIAG", args.condition, json.dumps(report), flush=True)
        if args.smoke:
            # The assay invokes set_state before each trial, including its
            # automatic replay. Stop before that second trial in smoke mode.
            restore = brain.set_state
            restored = False

            def restore_once(state):
                nonlocal restored
                if restored:
                    raise SmokeComplete
                restore(state)
                restored = True

            brain.set_state = restore_once
        return brain, circuit

    foraging.make_brain = diagnostic_brain
    assay_args = [
        "--manifest", MANIFEST, "--output", str(args.output), "--levels", str(LEVEL),
        "--seeds", *(["89"] if args.smoke else map(str, SEEDS)),
        "--arms", *(["both"] if args.smoke else ARMS),
        "--duration", "0.2" if args.smoke else "2.0", "--save-all",
    ]
    try:
        status = assay.main(assay_args)
    except SmokeComplete:
        print("smoke complete: one trial; replicate skipped", flush=True)
        return 0
    (args.output / "wiring.json").write_text(
        json.dumps({"condition": args.condition, "sides": report}, indent=2) + "\n", encoding="utf-8",
    )
    return status


class SmokeComplete(Exception):
    """Stop the assay just before its automatic replay."""


if __name__ == "__main__":
    raise SystemExit(main())

