"""Audit and score the 48 registered walking traces without building a brain."""

import argparse
import json
import math
from hashlib import sha256
from pathlib import Path
from statistics import mean

from support import ANCHOR_PATH, COMMAND, RESULTS, SIDES, load_json, stats, write_json
from walk import (
    ARMS,
    BEARINGS,
    SEEDS,
    leg,
    pilot,
    read_anchor,
    require_equivalence,
    trial_settings,
    trials,
)

import steer_pilot_score as base  # isort: skip

RRN_GATE = (4.69, 7.44)
COMMAND_IDS = [pair[side] for pair in COMMAND.values() for side in SIDES]


class BlindAuditSettings(dict):
    """Defer the inherited loader's blind exposure rejection to the input gate."""

    def __missing__(self, key):
        if key == "odor_blind":
            return False
        raise KeyError(key)


def load_trial(folder, arm, seed, bearing, settings, bindings, anchor_hash, *, fixture=False):
    from fly_reembodiment.motor import WalkingCommandReadout, reflected_turn_drive
    from fly_reembodiment.pipeline import ReadoutContext

    path = folder / "trace.jsonl"
    if not fixture:
        complete = load_json(folder / "complete.json")
        expected = {"kind": "stage_c", "arm": arm, "seed": seed, "bearing": bearing,
                    "simulated_s": 8, "rows": 400, "anchor_sha256": anchor_hash,
                    "trace_sha256": sha256(path.read_bytes()).hexdigest()}
        if any(complete[key] != value for key, value in expected.items()):
            raise ValueError(f"Invalid Stage C completion record: {folder}")
    config = settings(arm, seed, bearing)
    audit_config = config
    if config["odor_blind"]:
        if load_json(folder / "manifest.json")["config"]["odor_blind"] is not True:
            raise ValueError(f"Mismatched blind setting in {folder}")
        # The manifest's blind flag has been checked. Keep all other inherited checks.
        audit_config = BlindAuditSettings(config)
        del audit_config["odor_blind"]
    trial = base.load_trial(folder, arm, seed, bearing, fixture=fixture, settings=lambda *_: audit_config,
                            leg_columns=leg.SPIKE_COLUMNS, leg_bindings=bindings)
    trace = (json.loads(line) for line in path.read_bytes().splitlines())
    dt = trial["dt"]
    decoder = WalkingCommandReadout.for_native(COMMAND_IDS, config)
    applied = (0.0, 0.0)
    maximum = config["native_forward_curve"]["actuator_drive"][-1]
    for index, (row, logged) in enumerate(zip(trial["rows"], trace, strict=True)):
        command = logged["command_hz_exact"]
        forward = logged["forward_request"]
        if (not math.isfinite(command) or command < 0 or not math.isfinite(forward)
                or not 0 <= forward <= maximum + 1e-12
                or not base.valid_counts(logged["roadrunner_spikes"])
                or type(logged["labellum_on_sugar"]) is not bool
                or not logged["body_qpos"] or not all(map(math.isfinite, logged["body_qpos"]))):
            raise ValueError(f"Invalid anchor telemetry in {folder} sample {index}")
        counts = {cell: logged["spike_counts"][cell] for cell in COMMAND_IDS}
        motor = logged["neural_motor"]
        turn = motor["turn_delta"]
        if (any(type(count) is not int or count < 0 for count in counts.values())
                or not base.finite_vector(turn, 2) or (arm == "no_yaw" and any(turn))):
            raise ValueError(f"Invalid walking-command counts or turn in {folder} sample {index}")
        context = ReadoutContext(logged["input_time_s"], dt, False, counts)
        rates = {cell: count / dt for cell, count in counts.items()}
        request = decoder.read(rates, context)["forward"]
        decided = (request, request) if arm == "no_yaw" else reflected_turn_drive(
            request, turn, preserve_forward=True, stationary_yaw_curve=config.get("native_stationary_yaw_curve"),
        )
        comparisons = ((command, decoder.filtered), (forward, request), (motor["forward"], request),
                       *zip(logged["decided_drive"], decided, strict=True),
                       *zip(logged["drive"], applied, strict=True))
        if any(not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
               for actual, expected in comparisons):
            raise ValueError(f"Walking-command replay mismatch in {folder} sample {index}")
        applied = decided
        row.update(command_hz=command, forward_request=forward,
                   roadrunner_spikes=logged["roadrunner_spikes"],
                   labellum_on_sugar=logged["labellum_on_sugar"], eat_signal=logged["eat_signal"])
    return trial


def leg_gate(inputs):
    checks = {}
    for arm in ARMS:
        for bearing in BEARINGS:
            for i, side in enumerate(SIDES):
                for name in base.LEG_CLASSES:
                    rows = [inputs[arm, seed, bearing] for seed in SEEDS]
                    expected = stats(row[f"{name}_expected_drive_hz"][i] for row in rows)
                    mismatch = stats(row[f"{name}_drive_mismatch"][i] for row in rows)
                    counts = stats(row[f"{name}_spikes"][i] for row in rows)
                    coincident = stats(row[f"{name}_coincident_spikes"][i] for row in rows)
                    recruited = sum(count > 0 for count in coincident["values"])
                    checks[f"{arm}-{bearing}-{side}-{name}"] = {
                        "expected_drive_hz_sum": expected, "drive_mismatch_windows": mismatch,
                        "spikes": counts, "coincident_spikes": coincident, "seeds_with_spikes": recruited,
                        "pass": max(mismatch["values"]) == 0 and (
                            name == "claw" or min(expected["values"]) > 0 and recruited >= 3
                        ),
                    }
    return checks


def roadrunner_gate(measures):
    checks = {}
    for arm in ARMS:
        for side in SIDES:
            rates = [[measures[arm, seed, bearing][f"roadrunner_{side}_hz"] for bearing in BEARINGS]
                     for seed in SEEDS]
            summary = stats(rate for seed_rates in rates for rate in seed_rates)
            checks[f"{arm}-{side}"] = summary | {
                "within_seed_bearing_means": stats(map(mean, rates)),
                "pass": RRN_GATE[0] <= summary["mean"] <= RRN_GATE[1],
            }
    return checks


def score(root, anchor, *, anchor_hash=None, verified_source=None, fixture=False, leg_bindings=None):
    def settings(arm, seed, bearing):
        return trial_settings(arm, seed, bearing, anchor)

    if leg_bindings is None:
        pilot.setup_imports()
        leg_bindings = base.load_leg_bindings(settings("active", SEEDS[0], "left")["dataset_path"])
    saved = {key: load_trial(root / pilot.trial_name(*key), *key, settings, leg_bindings,
                             anchor_hash, fixture=fixture) for key in trials()}
    source_hashes = {trial["source_code"] for trial in saved.values()}
    if len(source_hashes) != 1 or not all(source_hashes):
        raise ValueError("Model source fingerprint missing or differs across runs")
    if not fixture and source_hashes != {verified_source}:
        raise ValueError("Stage C trials differ from the build that passed the equivalence gate")
    for seed in SEEDS:
        matched = [saved[arm, seed, bearing] for bearing in BEARINGS for arm in ARMS]
        if len({trial["field"] for trial in matched}) != 1:
            raise ValueError(f"Mirrored or matched plume fields differ for seed {seed}")
        if any(math.dist(matched[0]["start"], trial["start"]) > 1e-9 for trial in matched):
            raise ValueError(f"Starting pose differs for seed {seed}")

    inputs, odor = base.audit_inputs(saved, ARMS, SEEDS, leg.SPIKE_COLUMNS)
    for bearing in BEARINGS:
        for i, side in enumerate(SIDES):
            exposure = stats(max(row["odor"][i] for row in saved["blind", seed, bearing]["rows"])
                             for seed in SEEDS)
            odor[f"blind-{bearing}-{side}"] = {
                "max_exposure": exposure, "pass": max(exposure["values"]) == 0,
            }
    # Retain the leg-loop direct exposure gate, and the original pilot's matched
    # DM1 excess for both smell-on arms.
    for bearing in ("left", "right"):
        for i, side in enumerate(SIDES):
            excess = stats(inputs["no_yaw", seed, bearing]["dm1_spikes"][i]
                           - inputs["blind", seed, bearing]["dm1_spikes"][i] for seed in SEEDS)
            check = odor[f"no_yaw-{bearing}-{side}"]
            check["dm1_excess"] = excess
            check["pass"] &= excess["mean"] > excess["sd"]
    for key, trial in saved.items():
        for name in base.LEG_CLASSES:
            inputs[key][f"{name}_coincident_spikes"] = [
                sum(row[f"{name}_spikes"][i] for row in trial["rows"] if row[f"{name}_expected_drive_hz"][i] > 0)
                for i in range(len(SIDES))
            ]
    legs = leg_gate(inputs)
    saturation_hz = anchor["C_anchor"] * anchor["S_end"] / 7
    measures, yaw_series = {}, {}
    for key, trial in saved.items():
        measures[key], yaw_series[key] = base.movement(trial, walking=True)
        rows, dt = trial["rows"], trial["dt"]
        result = measures[key]
        result["walking_fraction"] = result["walking_s"] / (len(rows) * dt)
        for name in ("command_hz", "forward_request"):
            result[f"mean_{name}"] = mean(row[name] for row in rows)
        result["saturated_window_fraction"] = mean(row["command_hz"] >= saturation_hz for row in rows)
        for i, side in enumerate(SIDES):
            result[f"roadrunner_{side}_hz"] = sum(row["roadrunner_spikes"][i] for row in rows) / (len(rows) * dt)
        contact = [row["labellum_on_sugar"] for row in rows]
        result["labellum_on_sugar_s"] = sum(contact) * dt
        result["labellum_on_sugar_bouts"] = sum(on and not previous for previous, on in zip([False] + contact, contact))
        result["labellum_on_sugar_with_feeding_command_s"] = sum(
            row["labellum_on_sugar"] and row["eat_signal"] for row in rows
        ) * dt
    rrn = roadrunner_gate(measures)
    groups = {}
    for arm in ARMS:
        for bearing in BEARINGS:
            keys = [(arm, seed, bearing) for seed in SEEDS]
            groups[f"{arm}-{bearing}"] = {
                name: base.optional_distribution(measures[key][name] for key in keys) for name in measures[keys[0]]
            } | {
                name: ({side: stats(inputs[key][name][i] for key in keys) for i, side in enumerate(SIDES)}
                       if isinstance(value, list) else stats(inputs[key][name] for key in keys))
                for name, value in inputs[keys[0]].items()
            }
            groups[f"{arm}-{bearing}"]["yaw_over_time_deg"] = [
                stats(values) for values in zip(*(yaw_series[key] for key in keys), strict=True)
            ]
    active_progress = stats(mean(measures["active", seed, bearing]["radial_progress_mm"]
                                 for bearing in BEARINGS) for seed in SEEDS)
    report = {
        "seeds": SEEDS, "bearings": BEARINGS, "groups": groups, "anchor_sha256": anchor_hash,
        "model_source_sha256": next(iter(source_hashes)), "input_checks": odor,
        "leg_input_checks": legs, "roadrunner_input_checks": rrn,
        "roadrunner_gate_hz": RRN_GATE, "walking_speed_benchmark_mm_s": [6, 8],
        "saturation_threshold_hz": saturation_hz,
        "active_radial_progress_mm": active_progress,
        "DNa02_walking_benchmark_hz": 19.9,
        "leg_gate_limit": "Encoder replay checks delivery. Positive spikes show coincident activity. "
                          "All arms have legs on, so the matched legs-off recruitment contrast is unavailable.",
        "limits": "Development layouts and seeds. Steering-circuit claims require matched held-still evidence. "
                  "Sustained clipping limits interpretation of speed modulation.",
        "contact_reporting": "Report frame-verified mouth-on-sugar contacts. Calling a contact a meal also "
                             "requires the brain’s feeding command at the corresponding time.",
    }
    if not all(check["pass"] for check in (*odor.values(), *legs.values(), *rrn.values())):
        return report | {"verdict": "FAIL", "behavior": "UNREADABLE", "yaw_checks": None,
                         "progress_checks": None}

    yaw = {}
    for bearing, sign in (("left", 1), ("right", -1)):
        summary = groups[f"active-{bearing}"]["yaw_deg"]
        yaw[bearing] = sign * summary["mean"] > summary["sd"]
    progress = {}
    for control in ARMS[1:]:
        differences = stats(sum(measures["active", seed, bearing]["radial_progress_mm"]
                                - measures[control, seed, bearing]["radial_progress_mm"]
                                for bearing in BEARINGS) / len(BEARINGS) for seed in SEEDS)
        progress[control] = differences | {"pass": differences["mean"] > differences["sd"]}
    passes = all(yaw.values()) and all(check["pass"] for check in progress.values())
    report.update(verdict="PASS" if passes else "FAIL", yaw_checks=yaw, progress_checks=progress)
    if passes:
        report["interpretation"] = ("Active yaw follows the two lateral bearings and active radial progress "
                                    "exceeds both controls under the registered contrasts.")
    return report


def score_or_invalid(root, anchor, **kwargs):
    try:
        return score(root, anchor, **kwargs)
    except (KeyError, TypeError, ValueError, OSError, IndexError) as error:
        return {"verdict": "INVALID", "reason": str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS / "walk/score.json")
    args = parser.parse_args()
    path = ANCHOR_PATH
    try:
        gate = require_equivalence()
        anchor = read_anchor(path)
        result = score_or_invalid(
            RESULTS / "walk", anchor, anchor_hash=sha256(path.read_bytes()).hexdigest(),
            verified_source=gate["model_source_sha256"],
        )
    except (OSError, TypeError, KeyError, ValueError) as error:
        result = {"verdict": "INVALID", "reason": str(error)}
    write_json(args.output, result)
    print(result["verdict"], flush=True)
    return {"PASS": 0, "FAIL": 1, "INVALID": 2}[result["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
