"""Matched brain-steered finding and feeding trials with independent arena layouts."""

import argparse
import json
import math
import random
import subprocess
import sys
import tomllib
from collections import deque
from contextlib import ExitStack
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import find_food_test

from fly_reembodiment import foraging
from fly_reembodiment.cx_model import CxOutput
from fly_reembodiment.motor import (
    DNA01_GAIN,
    DNA02_GAIN,
    MeasuredSteeringReadout,
    WalkingCommandReadout,
    apply_turn_delta,
    reflected_turn_drive,
)
from fly_reembodiment.recording import environment_metadata, write_json

ARMS = ("active", "blind", "no-yaw")
MOTOR_MODES = ("legacy", "forward-only")
ROOT = Path("runs/brain-find-no-oracle")
FEEDING_TEMPLATE = (
    Path(__file__).resolve().parents[1]
    / "docs/results/brain-feeding-2026-12-02/frozen-protocol.json"
)
SEQUENCE_DEVELOPMENT = range(23000, 23004)
SEQUENCE_CONFIRMATION = range(23100, 23112)
NATIVE_DEVELOPMENT = range(24000, 24004)
NATIVE_CONFIRMATION = range(24100, 24112)
NATIVE_REPLAY_SEEDS = tuple(NATIVE_CONFIRMATION[:3])
PILOT = {1800: (-60, 1.5), 1801: (60, -1.5), 1802: (-105, -3), 1803: (105, 3)}
HEADINGS = (-120, -90, -60, 60, 90, 120)
OFFSETS = (-3, -1.5, 1.5, 3)
HOLDOUT = {
    1900 + 2 * i + j: (yaw, offset)
    for i, yaw in enumerate(HEADINGS)
    for j, offset in enumerate(OFFSETS[i % 2 :: 2])
}
_read_steering = MeasuredSteeringReadout.read
_walk = foraging.BehaviourChooser.walk


def settings(arm, seed, motor, *, pfl2=False):
    yaw, offset = (PILOT | HOLDOUT)[seed]
    config = find_food_test.config(
        "blind15" if arm == "blind" else "real15", seed, study="real-confirm"
    )
    config.update(
        foods_mm=[[12.0, offset]],
        wind_to_deg=180.0,
        spawn_yaw_deg=yaw,
    )
    config["cx_model"]["search_mode"] = "accumulate"
    if pfl2:
        config["cx_model"]["pfl2_drive"] = True
    if seed in HOLDOUT:
        config["keep_last_patch"] = True
        config["benchmark_arm"] = arm
    if motor == "forward-only":
        config["forward_only_turns"] = True
    return config


def disconnected(decoder, rates, context):
    _read_steering(decoder, rates, context)
    return {"turn": 0.0, "turn_delta": (0.0, 0.0)}


def brain_only_walk(chooser, signals):
    if "search_turn" in signals or "turn_delta" not in signals:
        raise RuntimeError("Walking must receive steering exclusively through the neural decoder")
    return _walk(chooser, signals)


def compass_with_local_inputs(stimulus):
    def sense(output, context):
        proprioception = SimpleNamespace(yaw_rad=context.obs.yaw_rad)
        odometry = {"walking_drive": context.extra["walking_drive"]}
        if "tarsal_feeding_bearing" in context.extra:
            odometry["tarsal_feeding_bearing"] = context.extra["tarsal_feeding_bearing"]
        return stimulus(output, SimpleNamespace(dt=context.dt, obs=proprioception, extra=odometry))

    return sense


def trial_root(motor, *, holdout, pfl2=False):
    root = ROOT / ("holdout" if holdout else "pilot")
    if motor != "legacy":
        root /= motor
    return root / "pfl2" if pfl2 else root


def freeze(motor, *, pfl2=False):
    root = trial_root(motor, holdout=True, pfl2=pfl2)
    path = root / "frozen-protocol.json"
    registration_root = ROOT / "holdout"
    existing = next(registration_root.rglob("frozen-protocol.json"), None)
    if existing is not None:
        raise FileExistsError(f"These confirmation seeds are already registered at {existing}")
    if any(registration_root.rglob("manifest.json")):
        raise ValueError("Register the controller before starting any confirmation trial")
    root.mkdir(parents=True, exist_ok=True)
    write_json(
        path,
        {
            "motor": motor,
            "pfl2": pfl2,
            "code_sha256": environment_metadata()["source"]["tree_sha256"],
            "settings": {
                f"{arm}-{seed}": settings(arm, seed, motor, pfl2=pfl2)
                for seed in HOLDOUT
                for arm in ARMS
            },
        },
    )
    print(f"Registered {len(HOLDOUT) * len(ARMS)} matched trials at {path}", flush=True)


def run(arm, seed, pilot_seconds, motor, *, pfl2=False):
    config = settings(arm, seed, motor, pfl2=pfl2)
    is_holdout = seed in HOLDOUT
    root = trial_root(motor, holdout=is_holdout, pfl2=pfl2)
    trial_name = f"{arm}-{seed}"
    if is_holdout:
        frozen = json.loads((root / "frozen-protocol.json").read_text(encoding="utf-8"))
        if (
            json.loads(json.dumps(config)) != frozen["settings"][trial_name]
            or environment_metadata()["source"]["tree_sha256"] != frozen["code_sha256"]
        ):
            raise ValueError("Confirmation settings or code differ from the frozen protocol")
    if seed in PILOT:
        config["max_duration_s"] = pilot_seconds
    destination = root / trial_name
    print(
        f"Running {arm} {seed} ({motor}), spawn yaw {config['spawn_yaw_deg']} deg, "
        f"sugar {config['foods_mm'][0]}, {config['max_duration_s']} s",
        flush=True,
    )
    run_config(arm, config, destination)


def run_config(arm, config, destination, dataset=find_food_test.DATASET):
    replay = None
    if config.get("neural_control") and arm == "active" and config["seed"] in NATIVE_REPLAY_SEEDS:
        from watch_fly import Session

        replay = Session("food", config, window=False)
        replay.brain_dataset = dataset
    with ExitStack() as interventions:
        if not config.get("neural_control"):
            interventions.enter_context(
                patch.object(foraging.BehaviourChooser, "walk", brain_only_walk)
            )
            interventions.enter_context(
                patch.object(CxOutput, "stimulus", compass_with_local_inputs(CxOutput.stimulus))
            )
        if arm == "no-yaw":
            interventions.enter_context(patch.object(MeasuredSteeringReadout, "read", disconnected))
        if replay is None:
            foraging.run_food_seeking(config, destination, dataset)
        else:
            metrics = foraging.run_food_seeking(config, destination, dataset, replay=replay)
            replay.finish_compute(destination, metrics["setup_wall_s"] + metrics["loop_wall_s"])
    print(score(destination, config, arm), flush=True)


def repeat_registered(arm, seed, registration, output, dataset=None):
    frozen = json.loads(registration.read_text(encoding="utf-8"))
    config = frozen["settings"].get(f"{arm}-{seed}")
    if config is None or config["benchmark_arm"] != arm or config["seed"] != seed:
        raise ValueError(f"The registration has no matching {arm} trial for seed {seed}")
    if (
        frozen.get("endpoint") in ("eat", "eat-both")
        and environment_metadata()["source"]["tree_sha256"] != frozen["code_sha256"]
    ):
        raise ValueError("Confirmation code differs from the frozen feeding protocol")
    if config.get("diagnostic") == "reflected_gait_with_plume_return":
        config["reflected_stride_turns"] = True
    if dataset is None:
        run_config(arm, config, output)
    else:
        run_config(arm, config, output, dataset)


def sequential_settings(template, seed):
    """Draw an arena before seeing any fly trajectory, in a shared steady wind."""
    rng = random.Random(seed)
    wind = rng.uniform(0, 360)
    dx, dy = math.cos(math.radians(wind)), math.sin(math.radians(wind))

    def point(upwind, across):
        return [round(-upwind * dx - across * dy, 8), round(-upwind * dy + across * dx, 8)]

    along = rng.uniform(10, 13)
    across = rng.choice((-1, 1)) * rng.uniform(1, 2.5)
    first = point(along, across)
    second = point(along + rng.uniform(7, 10), across + rng.uniform(-2.5, 2.5))
    first_bearing = math.degrees(math.atan2(first[1], first[0]))
    heading = first_bearing + rng.choice((-1, 1)) * rng.uniform(45, 135)
    return template | {
        "seed": seed,
        "foods_mm": [first, second],
        "food_meals_per_patch": 4,
        "spawn_yaw_deg": round((heading + 180) % 360 - 180, 8),
        "wind_to_deg": round(wind, 8),
    }


def freeze_sequence(registration, *, development=False, native_settings=None):
    if registration.exists():
        raise FileExistsError(f"The sequence protocol is already registered at {registration}")
    if native_settings is None:
        template = json.loads(FEEDING_TEMPLATE.read_text(encoding="utf-8"))["settings"][
            "active-22004"
        ]
        seeds = list(SEQUENCE_DEVELOPMENT if development else SEQUENCE_CONFIRMATION)
    else:
        template = tomllib.loads(native_settings.read_text(encoding="utf-8"))
        if not template.get("neural_control"):
            raise ValueError("Native registration requires native neural control")
        foraging.validate_food_config(template)
        seeds = list(NATIVE_DEVELOPMENT if development else NATIVE_CONFIRMATION)
    configs = {}
    for seed in seeds:
        active = sequential_settings(template, seed)
        for arm in ARMS:
            config = active | {"benchmark_arm": arm}
            if arm == "blind":
                config["odor_blind"] = True
            configs[f"{arm}-{seed}"] = config
    registration.parent.mkdir(parents=True, exist_ok=True)
    write_json(
        registration,
        {
            "endpoint": "eat-both",
            "development": development,
            "seeds": seeds,
            "minimum_active_meals": math.ceil(0.75 * len(seeds)),
            "code_sha256": environment_metadata()["source"]["tree_sha256"],
            "settings": configs,
        },
    )


def serving_times(rows, config, verified_meals):
    """Check the active source and serving balance against verified contact intervals."""
    dt = config["coupling_s"]
    meal_steps = round(config["eat_s"] / dt)
    portion = config["food_meals_per_patch"]
    foods = config["foods_mm"]
    ends = {round(onset / dt) + meal_steps for onset in verified_meals}
    balances = [portion] * len(foods)
    finished = [None] * len(foods)
    target = 0
    for i, row in enumerate(rows):
        if (
            row["food_index"] != target
            or row["food_mm"] != foods[target]
            or row["food_remaining_fraction"] != balances[target] / portion
            or row["food_patches_finished"] != balances.count(0)
            or (
                balances[target] == 0
                and (row["eating"] or row["feet_on_food"] or row["labellum_on_food"])
            )
        ):
            raise ValueError(f"Food state disagrees with verified serving balance at sample {i}")
        if i + 1 in ends:
            if balances[target] < 1:
                raise ValueError(f"Verified feeding after depletion at sample {i}")
            balances[target] -= 1
            if balances[target] == 0:
                finished[target] = (i + 1) * dt
                target = min(target + 1, len(foods) - 1)
    return finished, balances


def audit_neural_motor(rows, config, pump, steering=None, speed=None):
    """Recompute actuator requests and feeding output from the recorded brain trace."""
    previous = [0.0, 0.0]
    previous_feeding = {}
    timing = config.get("native_motor_timing")
    if timing not in (None, "next_window"):
        raise ValueError("Unrecognized native motor timing")
    causal_feeding = timing == "next_window"
    neck = config.get("neural_neck_pitch", False)
    abduction = causal_feeding and config.get("native_labellar_abduction", False)
    required = {"forward", "turn_delta", "proboscis", "eat"}
    if neck:
        required.add("neck_pitch_rad")
    if abduction:
        required.add("labellar_abduction")
    if not pump or not pump["ids"] or pump["threshold"] < 1 or pump["window_s"] <= 0:
        raise ValueError("Missing or invalid native pump readout binding")
    pump_ids = set(pump["ids"])
    dt = config["coupling_s"]
    context = SimpleNamespace(dt=dt)
    recent = deque(maxlen=max(1, round(pump["window_s"] / dt)))
    curve = config.get("native_stationary_yaw_curve")
    yaw = None
    if curve is not None and steering is None:
        raise ValueError("Missing native steering readout binding for the stationary yaw curve")
    if steering is not None:
        yaw = MeasuredSteeringReadout(
            steering["steering_ids"], steering["motor_ids"], config["max_reverse"],
            float(config.get("dna02_gain", DNA02_GAIN)), float(config.get("dna01_gain", DNA01_GAIN)),
            float(config.get("dng13_gain", 0.0)), float(config.get("p9_turn_gain", 0.0)),
            float(config.get("steer_lean", 0.0)),
        )
        yaw_ids = yaw.readout_ids
        yaw_disconnected = config.get("benchmark_arm") == "no-yaw"
    walking = None
    if config.get("native_forward_curve") is not None and speed is None:
        raise ValueError("Missing native walking readout binding for the forward curve")
    if speed is not None:
        walking_ids = speed.get("ids") if isinstance(speed, dict) else None
        if (
            not isinstance(walking_ids, list) or not walking_ids
            or any(not isinstance(cell, str) or not cell for cell in walking_ids)
            or len(set(walking_ids)) != len(walking_ids)
        ):
            raise ValueError("Missing or invalid native walking readout binding")
        walking = WalkingCommandReadout.for_native(walking_ids, config)
    for i, row in enumerate(rows):
        signals = row.get("neural_motor", {})
        if set(signals) != required:
            raise ValueError(f"Missing native neural motor output at sample {i}")
        counts = row.get("spike_counts", {})
        if not pump_ids.issubset(counts):
            raise ValueError(f"Missing pump spike counts at sample {i}")
        if walking is not None:
            if any(type(counts.get(cell)) is not int or counts[cell] < 0 for cell in walking_ids):
                raise ValueError(f"Missing or invalid walking spike counts at sample {i}")
            rates = {cell: counts[cell] / dt for cell in walking_ids}
            if walking.read(rates, context)["forward"] != signals["forward"]:
                raise ValueError(f"Native forward request disagrees with the walking spikes at sample {i}")
        if yaw is not None:
            if any(type(counts.get(cell)) is not int or counts[cell] < 0 for cell in yaw_ids):
                raise ValueError(f"Missing or invalid steering spike counts at sample {i}")
            rates = {cell: counts[cell] / dt for cell in yaw_ids}
            reconstructed = (0.0, 0.0) if yaw_disconnected else (
                _read_steering(yaw, rates, context)["turn_delta"]
            )
            if list(reconstructed) != signals["turn_delta"]:
                raise ValueError(f"Native yaw request disagrees with the steering spikes at sample {i}")
        recent.append(sum(counts[cell] for cell in pump_ids))
        pump_active = sum(recent) >= pump["threshold"]
        if config.get("reflected_stride_turns"):
            drive = reflected_turn_drive(
                signals["forward"], signals["turn_delta"], preserve_forward=True,
                stationary_yaw_curve=curve,
            )
        else:
            drive = apply_turn_delta(
                signals["forward"],
                signals["turn_delta"],
                config["max_reverse"],
                forward_only=config.get("forward_only_turns", False),
            )
        feeding = previous_feeding if causal_feeding else signals
        if (
            row["drive"] != previous
            or row["decided_drive"] != list(drive)
            or row["proboscis_extension"] != round(feeding.get("proboscis", 0.0), 4)
            or signals["eat"] != pump_active
            or (row["eating"] and not (signals["eat"] and row["labellum_on_food"]))
            or (neck and row.get("applied_neck_pitch_rad") != feeding.get("neck_pitch_rad", 0.0))
            or (abduction and row.get("labella", {}).get("motor_activation")
                != list(feeding.get("labellar_abduction", (0.0, 0.0))))
        ):
            raise ValueError(
                f"Actuation or feeding disagrees with the neural readout at sample {i}"
            )
        previous = list(drive)
        previous_feeding = signals


def score(folder, config, arm):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    expected = json.loads(json.dumps(config))
    if manifest["status"] != "complete" or any(
        manifest["config"].get(key) != value for key, value in expected.items()
    ):
        raise ValueError(f"Run incomplete or configuration differs: {folder}")
    with (folder / "trace.jsonl").open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    dt = config["coupling_s"]
    if len(rows) != round(config["max_duration_s"] / dt) or any(
        not math.isclose(row["input_time_s"], i * dt, rel_tol=0, abs_tol=1e-9)
        for i, row in enumerate(rows)
    ):
        raise ValueError(f"Missing or discontinuous trace samples: {folder}")
    # New manifests carry the pre-step heading. Older runs recorded only post-step poses.
    initial_yaw = manifest.get("initial_yaw_rad", rows[0]["yaw_rad"])
    if not isinstance(initial_yaw, (int, float)) or not math.isfinite(initial_yaw):
        raise ValueError(f"Run has an invalid starting yaw: {folder}")
    yaw_error = math.remainder(initial_yaw - math.radians(config["spawn_yaw_deg"]), math.tau)
    if abs(math.degrees(yaw_error)) > 1 or any(
        not math.isclose(row["wind_to_rad"], math.radians(config["wind_to_deg"])) for row in rows
    ):
        raise ValueError(f"Arena or starting pose differs from the protocol: {folder}")
    finite = config.get("food_meals_per_patch") is not None
    if not finite and any(row["food_mm"] != config["foods_mm"][0] for row in rows):
        raise ValueError(f"Food position differs from the single-patch protocol: {folder}")
    if arm == "blind" and any(any(row["odor"]) for row in rows):
        raise ValueError(f"Odor reached the odor-blind fly: {folder}")
    if arm == "no-yaw" and any(a != b for row in rows for a, b in (row["decided_drive"],)):
        raise ValueError(f"The disconnected arm sent a turning command: {folder}")
    if config.get("neural_control"):
        foraging.validate_food_config(config)
        steering = manifest.get("steering_readout")
        speed = manifest.get("speed_readout")
        if config.get("seed") in NATIVE_CONFIRMATION and (steering is None or speed is None):
            raise ValueError(f"Native confirmation is missing steering or walking bindings: {folder}")
        audit_neural_motor(rows, manifest["config"], manifest.get("pump_readout"), steering, speed)
    contact = next(
        (a["input_time_s"] for a, b in pairwise(rows) if a["feet_on_food"] and b["feet_on_food"]),
        None,
    )
    verified_meals = find_food_test.verified_meal_times(rows, config)
    if (
        "verified_meals" in manifest.get("metrics", {})
        and len(verified_meals) != manifest["metrics"]["verified_meals"]
    ):
        raise ValueError(f"Runtime meal count disagrees with the contact audit: {folder}")
    result = {
        "contact_s": contact,
        "meals_s": verified_meals,
        "closest_antenna_mm": min(row["distance_to_food_mm"] for row in rows),
        "code_sha256": manifest.get("environment", {}).get("source", {}).get("tree_sha256"),
    }
    if finite:
        times, balances = serving_times(rows, config, verified_meals)
        if balances != manifest["metrics"]["food_bouts_remaining"]:
            raise ValueError(f"Serving balance disagrees with the manifest: {folder}")
        result["servings_finished_s"] = times
    return result


def comparison(active, control):
    active_only = sum(a and not c for a, c in zip(active, control, strict=True))
    control_only = sum(c and not a for a, c in zip(active, control, strict=True))
    discordant = active_only + control_only
    p_value = sum(math.comb(discordant, i) for i in range(active_only, discordant + 1))
    return {
        "active_only": active_only,
        "control_only": control_only,
        "p_value": p_value / 2**discordant,
    }


def feeding_summary(registration, root):
    frozen = json.loads(registration.read_text(encoding="utf-8"))
    endpoint = frozen["endpoint"]
    if endpoint not in ("eat", "eat-both"):
        raise ValueError("The frozen protocol must specify verified eating as its endpoint")
    configs = frozen["settings"]
    seeds = frozen["seeds"]
    if (
        len(set(seeds)) != len(seeds)
        or not 1 <= frozen["minimum_active_meals"] <= len(seeds)
        or set(configs) != {f"{arm}-{seed}" for arm in ARMS for seed in seeds}
    ):
        raise ValueError("A feeding protocol must have the same distinct seeds in all three arms")
    limits = {
        "coupling_s": 0.02,
        "eat_s": 0.4,
        "food_radius_mm": 1.5,
        "proboscis_touch_height_mm": 0.06,
        "eating_rule": "brain",
        "max_duration_s": 30.0,
        "proboscis": True,
    }
    for seed in seeds:
        active = configs[f"active-{seed}"]
        if (
            active["benchmark_arm"] != "active"
            or active["seed"] != seed
            or active.get("odor_blind")
            or active.get("feeding_reach")
            or any(active.get(key) != value for key, value in limits.items())
        ):
            raise ValueError(f"Trial {seed} does not meet the physical feeding protocol")
        if endpoint == "eat-both" and (
            len(active["foods_mm"]) != 2
            or active.get("food_meals_per_patch") != 4
            or not (active.get("neural_control") or active.get("tarsal_feeding_approach"))
        ):
            raise ValueError(f"Trial {seed} must use two finite servings and contact-based feeding")
        for arm in ARMS[1:]:
            control = active | {"benchmark_arm": arm}
            if arm == "blind":
                control["odor_blind"] = True
            if configs[f"{arm}-{seed}"] != control:
                raise ValueError(
                    f"Control settings differ beyond the registered intervention: {arm}-{seed}"
                )
    results = {arm: {} for arm in ARMS}
    pending = {arm: [] for arm in ARMS}
    for arm in ARMS:
        for seed in seeds:
            name = f"{arm}-{seed}"
            try:
                result = score(root / name, configs[name], arm)
            except (FileNotFoundError, ValueError):
                pending[arm].append(seed)
                continue
            if result["code_sha256"] != frozen["code_sha256"]:
                raise ValueError(f"Run code fingerprint differs from the feeding protocol: {name}")
            results[arm][seed] = result
    report = {"endpoint": endpoint, "results": results, "pending": pending}
    if not any(pending.values()):

        def met_endpoint(result):
            if endpoint == "eat-both":
                return all(t is not None for t in result["servings_finished_s"])
            return bool(result["meals_s"])

        ate = {arm: [met_endpoint(results[arm][seed]) for seed in seeds] for arm in ARMS}
        counts = {arm: sum(outcomes) for arm, outcomes in ate.items()}
        paired = {arm: comparison(ate["active"], ate[arm]) for arm in ARMS[1:]}
        report.update(
            trials_that_ate=counts,
            paired=paired,
            passed=(
                counts["active"] >= frozen["minimum_active_meals"]
                and all(result["p_value"] < 0.05 for result in paired.values())
            ),
        )
    return report


def summary(motor, *, pfl2=False):
    results, pending = {}, {}
    root = trial_root(motor, holdout=True, pfl2=pfl2)
    for arm in ARMS:
        results[arm], pending[arm] = {}, []
        for seed in HOLDOUT:
            folder = root / f"{arm}-{seed}"
            try:
                results[arm][seed] = score(folder, settings(arm, seed, motor, pfl2=pfl2), arm)
            except (FileNotFoundError, ValueError):
                pending[arm].append(seed)
    report = {"endpoint": "find", "pending": pending, "results": results}
    if not any(pending.values()):
        frozen = json.loads((root / "frozen-protocol.json").read_text(encoding="utf-8"))
        hashes = {result["code_sha256"] for arm in results.values() for result in arm.values()}
        if hashes != {frozen["code_sha256"]}:
            raise ValueError("The confirmation traces must all use the preregistered code version")
        outcomes = {
            arm: [results[arm][seed]["contact_s"] is not None for seed in HOLDOUT] for arm in ARMS
        }
        contacts = {arm: sum(values) for arm, values in outcomes.items()}
        paired = {arm: comparison(outcomes["active"], outcomes[arm]) for arm in ARMS[1:]}
        report.update(
            contacts=contacts,
            paired=paired,
            passed=contacts["active"] >= 9 and all(r["p_value"] < 0.05 for r in paired.values()),
        )
    print(json.dumps(report, indent=2))


def batch(motor, worker, *, pfl2=False):
    root = trial_root(motor, holdout=True, pfl2=pfl2)
    frozen = json.loads((root / "frozen-protocol.json").read_text(encoding="utf-8"))
    for seed in tuple(HOLDOUT)[worker::2]:
        for arm in ARMS:
            destination = root / f"{arm}-{seed}"
            if destination.exists():
                result = score(destination, settings(arm, seed, motor, pfl2=pfl2), arm)
                if result["code_sha256"] != frozen["code_sha256"]:
                    raise ValueError(f"Trial code differs from frozen protocol: {destination}")
                continue
            subprocess.run(
                [
                    sys.executable,
                    "-u",
                    __file__,
                    "run",
                    "--arm",
                    arm,
                    "--seed",
                    str(seed),
                    "--motor",
                    motor,
                ]
                + (["--pfl2"] if pfl2 else []),
                check=True,
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    trial = sub.add_parser("run")
    trial.add_argument("--arm", choices=ARMS, default="active")
    trial.add_argument("--seed", type=int, choices=(*PILOT, *HOLDOUT), required=True)
    trial.add_argument("--pilot-seconds", type=float, default=8.0)
    trial.add_argument("--motor", choices=MOTOR_MODES, default="legacy")
    repeat = sub.add_parser("repeat", help="Repeat an archived trial using the current runner")
    repeat.add_argument("--registration", type=Path, required=True)
    repeat.add_argument("--arm", choices=ARMS, required=True)
    repeat.add_argument("--seed", type=int, required=True)
    repeat.add_argument("--output", type=Path, required=True)
    repeat.add_argument("--dataset", type=Path)
    feeding = sub.add_parser(
        "feeding-summary", help="Score verified meals on frozen matched trials"
    )
    feeding.add_argument("--registration", type=Path, required=True)
    feeding.add_argument("--runs", type=Path, required=True)
    sequence = sub.add_parser("sequential-freeze", help="Register matched two-serving layouts")
    sequence.add_argument("--registration", type=Path, required=True)
    sequence.add_argument("--development", action="store_true")
    sequence.add_argument("--native-settings", type=Path)
    batch_cmd = sub.add_parser("batch")
    batch_cmd.add_argument("--worker", choices=(0, 1), type=int, required=True)
    for command in (sub.add_parser("freeze"), batch_cmd, sub.add_parser("summary")):
        command.add_argument("--motor", choices=MOTOR_MODES, required=True)
    for command in sub.choices.values():
        command.add_argument("--pfl2", action="store_true")
    args = parser.parse_args()
    if args.command == "run":
        run(args.arm, args.seed, args.pilot_seconds, args.motor, pfl2=args.pfl2)
    elif args.command == "repeat":
        repeat_registered(args.arm, args.seed, args.registration, args.output, args.dataset)
    elif args.command == "freeze":
        freeze(args.motor, pfl2=args.pfl2)
    elif args.command == "batch":
        batch(args.motor, args.worker, pfl2=args.pfl2)
    elif args.command == "feeding-summary":
        print(json.dumps(feeding_summary(args.registration, args.runs), indent=2))
    elif args.command == "sequential-freeze":
        freeze_sequence(
            args.registration, development=args.development, native_settings=args.native_settings
        )
    else:
        summary(args.motor, pfl2=args.pfl2)


if __name__ == "__main__":
    main()
