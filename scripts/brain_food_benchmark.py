"""Matched food-finding runs with independently set start heading, wind, and sugar."""

import argparse
import json
import math
import subprocess
import sys
from contextlib import ExitStack
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import find_food_test

from fly_reembodiment import foraging
from fly_reembodiment.cx_model import CxOutput
from fly_reembodiment.motor import MeasuredSteeringReadout
from fly_reembodiment.recording import environment_metadata, write_json

ARMS = ("active", "blind", "no-yaw")
MOTOR_MODES = ("legacy", "forward-only")
ROOT = Path("runs/brain-find-no-oracle")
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


def run_config(arm, config, destination):
    with ExitStack() as interventions:
        interventions.enter_context(
            patch.object(foraging.BehaviourChooser, "walk", brain_only_walk)
        )
        interventions.enter_context(
            patch.object(CxOutput, "stimulus", compass_with_local_inputs(CxOutput.stimulus))
        )
        if arm == "no-yaw":
            interventions.enter_context(patch.object(MeasuredSteeringReadout, "read", disconnected))
        foraging.run_food_seeking(config, destination, find_food_test.DATASET)
    print(score(destination, config, arm), flush=True)


def repeat_registered(arm, seed, registration, output):
    frozen = json.loads(registration.read_text(encoding="utf-8"))
    config = frozen["settings"].get(f"{arm}-{seed}")
    if config is None or config["benchmark_arm"] != arm or config["seed"] != seed:
        raise ValueError(f"The registration has no matching {arm} trial for seed {seed}")
    if config.get("diagnostic") == "reflected_gait_with_plume_return":
        config["reflected_stride_turns"] = True
    run_config(arm, config, output)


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
        not math.isclose(row["wind_to_rad"], math.radians(config["wind_to_deg"]))
        or row["food_mm"] != config["foods_mm"][0]
        for row in rows
    ):
        raise ValueError(f"Arena or starting pose differs from the protocol: {folder}")
    if arm == "blind" and any(any(row["odor"]) for row in rows):
        raise ValueError(f"Odor reached the odor-blind fly: {folder}")
    if arm == "no-yaw" and any(a != b for row in rows for a, b in (row["decided_drive"],)):
        raise ValueError(f"The disconnected arm sent a turning command: {folder}")
    contact = next(
        (a["input_time_s"] for a, b in pairwise(rows) if a["feet_on_food"] and b["feet_on_food"]),
        None,
    )
    return {
        "contact_s": contact,
        "meals_s": find_food_test.verified_meal_times(rows, config),
        "closest_antenna_mm": min(row["distance_to_food_mm"] for row in rows),
        "code_sha256": manifest.get("environment", {}).get("source", {}).get("tree_sha256"),
    }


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
    report = {"pending": pending, "results": results}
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
        repeat_registered(args.arm, args.seed, args.registration, args.output)
    elif args.command == "freeze":
        freeze(args.motor, pfl2=args.pfl2)
    elif args.command == "batch":
        batch(args.motor, args.worker, pfl2=args.pfl2)
    else:
        summary(args.motor, pfl2=args.pfl2)


if __name__ == "__main__":
    main()
