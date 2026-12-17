"""Validate and score the registered steering pilot from its saved traces."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean, stdev

from steer_pilot_run import (
    ARMS, BEARINGS, SEEDS, START_XY, START_YAW, to_canonical, trial_name, trial_settings, trials,
)

SIDES = ("left", "right")
LEG_CLASSES = ("hook", "claw", "club", "touch")


def distribution(values):
    values = list(values)
    return {"n": len(values), "mean": mean(values), "sd": stdev(values), "values": values}


def finite_vector(values, size):
    return len(values) == size and all(math.isfinite(value) for value in values)


def valid_counts(values):
    return len(values) == 2 and all(type(value) is int and value >= 0 for value in values)


def field_sample(puffs, wind, bearing):
    wind_xy = to_canonical((math.cos(wind), math.sin(wind)), bearing)
    # Integer coordinates avoid signed zero and sub-nanometre roundoff after rotation.
    canonical_puffs = [
        tuple(round(v * 1000) for v in (*to_canonical(puff, bearing, point=True), puff[2]))
        for puff in puffs
    ]
    return repr((tuple(round(v * 1e8) for v in wind_xy), canonical_puffs)).encode()


def load_leg_bindings(dataset):
    from fly_reembodiment.brain.malecns import annotations
    from fly_reembodiment.leg_senses import bind_cells

    return bind_cells(annotations(Path(dataset)))


class LegInputAudit:
    def __init__(self, bindings, enabled):
        from fly_reembodiment.leg_senses import CLASSES, LEG_NAMES

        self.bindings = bindings
        self.enabled = enabled
        self.history = {}
        self.cells = {
            name: [[cell for leg in LEG_NAMES if leg[0] == side[0]
                    for typ in types for cell in bindings[leg][typ]] for side in SIDES]
            for name, types in CLASSES.items()
        }

    def sample(self, telemetry, index):
        from fly_reembodiment.leg_senses import LEG_NAMES, LegSample, encode_window

        recorded = telemetry["samples"]
        samples = {}
        if self.enabled:
            if not isinstance(recorded, dict) or set(recorded) != set(LEG_NAMES):
                raise ValueError("Missing or invalid leg body samples")
            for leg in LEG_NAMES:
                sample = LegSample(**recorded[leg])
                if (
                    not finite_vector((sample.angle_deg, sample.rate_deg_s), 2)
                    or not 0 <= sample.angle_deg <= 180
                    or type(sample.tarsus_contact) is not bool
                    or sample.tarsus_contact and (index == 0 or not leg.endswith("f"))
                ):
                    raise ValueError(f"Invalid leg body sample for {leg}")
                samples[leg] = sample
        elif recorded is not None:
            raise ValueError("Unexpected leg body samples in legs-off trace")
        rates, self.history = encode_window(self.bindings, samples, self.history, enabled=self.enabled)
        output = {}
        for name, sides in self.cells.items():
            drive = telemetry["drive_hz"][name]
            if not finite_vector(drive, 2) or min(drive) < 0:
                raise ValueError(f"Invalid {name} encoder drive")
            expected = [sum(rates.get(cell, 0.0) for cell in cells) for cells in sides]
            output[f"{name}_expected_drive_hz"] = expected
            output[f"{name}_drive_mismatch"] = [actual != wanted for actual, wanted in
                                                zip(drive, expected, strict=True)]
        return output


def load_trial(folder, arm, seed, bearing, *, fixture=False, settings=trial_settings, leg_columns=(),
               leg_bindings=None):
    config = settings(arm, seed, bearing)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "complete" or any(
        manifest["config"].get(key) != value for key, value in config.items()
    ):
        raise ValueError(f"Incomplete trial or mismatched settings in {folder}")
    metrics = manifest["metrics"]
    if metrics["neural_computation"] is not True and not fixture:
        raise ValueError(f"Missing neural computation in {folder}")
    dt = config["coupling_s"]
    if not math.isclose(metrics["simulated_s"], config["max_duration_s"]):
        raise ValueError(f"Incorrect simulated duration in {folder}")
    food = config["foods_mm"][0]
    start_yaw = manifest["initial_yaw_rad"]
    if not math.isclose(start_yaw, START_YAW, abs_tol=1e-9):
        raise ValueError(f"Incorrect initial yaw in {folder}")
    field = sha256()
    samples = []
    leg_audit = LegInputAudit(leg_bindings, config["leg_mechanosensation"]) if leg_columns else None
    with (folder / "trace.jsonl").open(encoding="utf-8") as stream:
        for i, line in enumerate(stream):
            row = json.loads(line)
            odor, orn, dm1 = (row[k] for k in ("odor", "orn_spikes", "dm1_spikes"))
            if (
                not math.isclose(row["input_time_s"], i * dt, rel_tol=0, abs_tol=1e-9)
                or row["food_mm"] != food
                or not math.isclose(row["wind_to_rad"], math.radians(config["wind_to_deg"]))
                or not finite_vector(odor, 2) or min(odor) < 0
                or not valid_counts(orn) or not valid_counts(dm1)
                or any(count > total for count, total in zip(dm1, orn, strict=True))
                or not finite_vector(row["position_mm"], 3)
                or not math.isfinite(row["yaw_rad"])
            ):
                raise ValueError(f"Invalid sample {i} in {folder}")
            if config["odor_blind"] and any(odor):
                raise ValueError(f"Odour reached blind antennae at sample {i} in {folder}")
            for channel in ("drive", "decided_drive"):
                drive = row[channel]
                if not finite_vector(drive, 2) or (arm == "no-yaw" and drive[0] != drive[1]):
                    raise ValueError(f"Invalid {channel} at sample {i} in {folder}")
            if not row["puffs"]:
                raise ValueError(f"Empty plume at sample {i} in {folder}")
            field.update(field_sample(row["puffs"], row["plume_wind_from_rad"], bearing))
            samples.append({key: row[key] for key in (
                "odor", "orn_spikes", "dm1_spikes", "position_mm", "yaw_rad",
            )})
            for name in leg_columns:
                counts = row["leg_spikes"][name]
                if not valid_counts(counts):
                    raise ValueError(f"Invalid {name} spike counts at sample {i} in {folder}")
                samples[-1][f"{name}_spikes"] = counts
            if leg_audit is not None:
                try:
                    samples[-1].update(leg_audit.sample(row["leg_input"], i))
                except (KeyError, TypeError, ValueError) as error:
                    raise ValueError(f"Invalid leg telemetry at sample {i} in {folder}: {error}") from error
    if len(samples) != round(config["max_duration_s"] / dt):
        raise ValueError(f"Missing trace samples in {folder}")
    start = [p - d for p, d in zip(samples[-1]["position_mm"], metrics["displacement_mm"], strict=True)]
    if not finite_vector(start, 3) or math.dist(start[:2], START_XY) > 1e-9:
        raise ValueError(f"Incorrect initial position in {folder}")
    code = manifest["environment"]["source"]["tree_sha256"]
    return {
        "rows": samples, "field": field.hexdigest(), "source_code": code,
        "start": start, "start_yaw": start_yaw, "food": food, "dt": dt,
    }


def audit_inputs(saved, arms=ARMS, seeds=SEEDS, leg_columns=()):
    inputs = {}
    for key, trial in saved.items():
        _, _, bearing = key
        rows = trial["rows"]
        inputs[key] = {
            label: [reduce(row[label][i] for row in rows) for i in range(2)]
            for label, reduce in (("odor", mean), ("orn_spikes", sum), ("dm1_spikes", sum),
                                  *((f"{name}_spikes", sum) for name in leg_columns))
        }
        contrasts = [row["odor"][0] - row["odor"][1] for row in rows]
        inputs[key]["odor_left_minus_right"] = mean(contrasts)
        if bearing in ("left", "right"):
            sign = 1 if bearing == "left" else -1
            inputs[key]["target_side_stronger_fraction"] = mean(sign * c > 0 for c in contrasts)
            inputs[key]["odor_tie_fraction"] = mean(c == 0 for c in contrasts)
        if leg_columns:
            inputs[key]["exposed_dm1_spikes"] = [
                sum(row["dm1_spikes"][i] for row in rows if row["odor"][i] > 0) for i in range(2)
            ]
            for name in LEG_CLASSES:
                for label in (f"{name}_expected_drive_hz", f"{name}_drive_mismatch"):
                    inputs[key][label] = [sum(row[label][i] for row in rows) for i in range(2)]
    checks = {}
    active, blind, other = arms
    for arm in (active, other):
        for bearing in ("left", "right"):
            for i, side in enumerate(SIDES):
                odor = distribution(inputs[arm, seed, bearing]["odor"][i] for seed in seeds)
                if leg_columns and arm == other:
                    exposed = distribution(inputs[arm, seed, bearing]["exposed_dm1_spikes"][i] for seed in seeds)
                    checks[f"{arm}-{bearing}-{side}"] = {
                        "odor": odor, "exposed_dm1_spikes": exposed,
                        "pass": min(odor["values"]) > 0 and min(exposed["values"]) > 0,
                    }
                    continue
                excess = distribution(
                    inputs[arm, seed, bearing]["dm1_spikes"][i]
                    - inputs[blind, seed, bearing]["dm1_spikes"][i]
                    for seed in seeds
                )
                checks[f"{arm}-{bearing}-{side}"] = {
                    "odor": odor, "dm1_excess": excess,
                    "pass": odor["mean"] > 0 and excess["mean"] > excess["sd"],
                }
    return inputs, checks


def audit_legs(inputs, arms, seeds):
    checks = {}
    off = arms[-1]
    for arm in arms:
        for bearing in BEARINGS:
            for i, side in enumerate(SIDES):
                for name in LEG_CLASSES:
                    rows = [inputs[arm, seed, bearing] for seed in seeds]
                    expected = distribution(row[f"{name}_expected_drive_hz"][i] for row in rows)
                    mismatch = distribution(row[f"{name}_drive_mismatch"][i] for row in rows)
                    check = {"expected_drive_hz_sum": expected, "drive_mismatch_windows": mismatch,
                             "pass": max(mismatch["values"]) == 0}
                    if arm != off:
                        excess = distribution(
                            row[f"{name}_spikes"][i] - inputs[off, seed, bearing][f"{name}_spikes"][i]
                            for row, seed in zip(rows, seeds, strict=True)
                        )
                        recruited = sum(count > 0 for count in excess["values"])
                        check.update(spike_excess=excess, seeds_with_spike_excess=recruited)
                        if name != "claw":
                            check["pass"] &= min(expected["values"]) > 0 and recruited >= 3
                    checks[f"{arm}-{bearing}-{side}-{name}"] = check
    return checks


def movement(trial, *, walking=False):
    start, food = trial["start"][:2], trial["food"]
    rows = trial["rows"]
    xy = [start] + [row["position_mm"][:2] for row in rows]
    headings = [trial["start_yaw"]] + [row["yaw_rad"] for row in rows]
    errors = [
        abs(math.degrees(math.remainder(math.atan2(food[1] - y, food[0] - x) - yaw, math.tau)))
        for yaw, (x, y) in zip(headings, xy, strict=True)
    ]
    yaw_series = [0.0]
    for a, b in zip(headings, headings[1:]):
        yaw_series.append(yaw_series[-1] + math.degrees(math.remainder(b - a, math.tau)))
    distances = [math.dist(a, b) for a, b in zip(xy, xy[1:])]
    measures = {
        "yaw_deg": yaw_series[-1],
        "radial_progress_mm": math.dist(start, food) - math.dist(xy[-1], food),
        "path_length_mm": sum(distances),
        "initial_heading_error_deg": errors[0],
        "mean_heading_error_deg": mean(errors[1:]),
        "final_heading_error_deg": errors[-1],
    }
    if walking:
        dt = trial["dt"]
        speeds = [distance / dt for distance in distances]
        windows = [i for i, speed in enumerate(speeds) if speed > 1.0]
        walking_s = len(windows) * dt
        measures.update(walking_s=walking_s, mean_horizontal_speed_mm_s=mean(speeds))
        measures["mean_walking_speed_mm_s"] = mean(speeds[i] for i in windows) if windows else None
        for side_index, side in enumerate(SIDES):
            counts = sum(rows[i]["DNa02_spikes"][side_index] for i in windows)
            measures[f"DNa02_{side}_walking_hz"] = counts / walking_s if windows else None
    return measures, yaw_series


def optional_distribution(values):
    values = list(values)
    defined = [value for value in values if value is not None]
    return {"n": len(defined), "mean": mean(defined) if defined else None,
            "sd": stdev(defined) if len(defined) >= 2 else None, "values": values}


def score(root, *, fixture=False, arms=ARMS, seeds=SEEDS, settings=trial_settings, leg_columns=(),
          leg_bindings=None):
    if leg_columns and leg_bindings is None:
        leg_bindings = load_leg_bindings(settings(arms[0], seeds[0], BEARINGS[0])["dataset_path"])
    saved = {
        (arm, seed, bearing): load_trial(root / trial_name(arm, seed, bearing), arm, seed, bearing,
                                        fixture=fixture, settings=settings, leg_columns=leg_columns,
                                        leg_bindings=leg_bindings)
        for arm, seed, bearing in trials(seeds, arms)
    }
    source_hashes = {trial["source_code"] for trial in saved.values()}
    if len(source_hashes) != 1 or not all(source_hashes):
        raise ValueError("Model source fingerprint missing or differs across runs")
    for seed in seeds:
        if len({saved[arm, seed, bearing]["field"] for arm in arms for bearing in BEARINGS}) != 1:
            raise ValueError(f"Mirrored or matched plume fields differ for seed {seed}")
        starts = [saved[arm, seed, bearing]["start"] for arm in arms for bearing in BEARINGS]
        if any(math.dist(starts[0], start) > 1e-9 for start in starts):
            raise ValueError(f"Starting body pose differs for seed {seed}")
    inputs, input_checks = audit_inputs(saved, arms, seeds, leg_columns)
    leg_checks = audit_legs(inputs, arms, seeds) if leg_columns else {}
    measures, series = {}, {}
    for key, trial in saved.items():
        measures[key], series[key] = movement(trial, walking=bool(leg_columns))
    groups = {}
    for arm in arms:
        for bearing in BEARINGS:
            keys = [(arm, seed, bearing) for seed in seeds]
            summaries = {
                name: optional_distribution(measures[key][name] for key in keys)
                for name in measures[keys[0]]
            }
            for name, value in inputs[keys[0]].items():
                if isinstance(value, list):
                    summaries[name] = {
                        side: distribution(inputs[key][name][i] for key in keys)
                        for i, side in enumerate(SIDES)
                    }
                else:
                    summaries[name] = distribution(inputs[key][name] for key in keys)
            summaries["yaw_over_time_deg"] = [
                distribution(values) for values in zip(*(series[key] for key in keys), strict=True)
            ]
            groups[f"{arm}-{bearing}"] = summaries
    input_passes = all(check["pass"] for check in (*input_checks.values(), *leg_checks.values()))
    report = {
        "input_checks": input_checks,
        "groups": groups, "seeds": seeds, "coupling_s": next(iter(saved.values()))["dt"],
        "model_source_sha256": next(iter(source_hashes)),
        "limits": "Development layouts only. Cannot isolate a steering circuit, rule out gait "
                  "or plume effects, or establish feeding performance or generalization.",
        "review": "Mechanical score only. Independent review is required before claiming success.",
    }
    if leg_columns:
        report["leg_input_checks"] = leg_checks
        if not input_passes:
            return report | {"verdict": "FAIL", "behavior": "UNREADABLE", "yaw_checks": None,
                             "progress_checks": None}
    active = arms[0]
    yaw = {}
    for bearing, sign in (("left", 1), ("right", -1)):
        stats = groups[f"{active}-{bearing}"]["yaw_deg"]
        yaw[bearing] = sign * stats["mean"] > stats["sd"]
    progress = {}
    for arm in arms[1:]:
        difference = distribution(
            mean(
                measures[active, seed, bearing]["radial_progress_mm"]
                - measures[arm, seed, bearing]["radial_progress_mm"]
                for bearing in BEARINGS
            )
            for seed in seeds
        )
        progress[arm] = difference | {"pass": difference["mean"] > difference["sd"]}
    passes = (
        input_passes
        and all(yaw.values())
        and all(check["pass"] for check in progress.values())
    )
    return report | {
        "verdict": "PASS" if passes else "FAIL",
        "yaw_checks": yaw, "progress_checks": progress,
    }


def main(**score_options):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = score(args.results, **score_options)
    except (KeyError, TypeError, ValueError, OSError, IndexError) as error:
        result = {"verdict": "INVALID", "reason": str(error)}
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(result["verdict"], flush=True)
    return {"PASS": 0, "FAIL": 1, "INVALID": 2}[result["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
