"""Right-copied walking test (docs/tracks/right-copied-walk-PLAN.md): run one registered Stage C trial or one separate 200 ms engineering smoke."""

import argparse
import json
import math
import os
import sys
import time
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from support import (
    ANCHOR_PATH,
    ANCHOR_ROOT,
    ANCHOR_SHA256,
    RESULTS,
    ROOT,
    RRN,
    RRN_SOURCE,
    SIDES,
    load_json,
    load_module,
    sided_positions,
    staggered_start,
    write_json,
)

leg = load_module("speed_anchor_leg_loop", ROOT / "runs/leg-loop/run.py")
pilot = leg.pilot
ARMS = ("active", "blind", "no_yaw")
SEEDS = (24208, 24209, 24210, 24211)
BEARINGS = leg.BEARINGS
SMOKE_SEED = 24390


def trial_settings(arm, seed, bearing, anchor, *, smoke=False):
    config = leg.trial_settings("legs_on_active", seed, bearing)
    return config | anchor["decoder_config"] | {
        "benchmark_arm": arm,
        "odor_blind": arm == "blind",
        "resting_firing": [{"type": "CB0257", "hz": 6.0, "source": RRN_SOURCE}],
        "max_duration_s": 0.2 if smoke else pilot.SECONDS,
        "malecns_mirror_left_orns": False,
        "malecns_mirror_all_orns": "left",  # diagnostic: both antennae carry the right antenna's cells
    }


def trials():
    return pilot.trials(SEEDS, ARMS)


def read_anchor(path):
    canonical = ANCHOR_PATH
    plan_copy = ANCHOR_ROOT / "anchor.json"
    if (path.resolve() != canonical
            or sha256(canonical.read_bytes()).hexdigest() != ANCHOR_SHA256
            or canonical.read_bytes() != plan_copy.read_bytes()
            or canonical.with_suffix(".sha256").read_bytes()
            != plan_copy.with_suffix(".sha256").read_bytes()):
        raise ValueError("Stage C requires the unchanged frozen speed-anchor calibration")
    sys.path.append(str(ANCHOR_ROOT))
    from anchor import read_frozen

    return read_frozen(canonical)


def run_trial(arm, seed, bearing, anchor_path, output, *, smoke=False, equivalence=False):
    from fly_reembodiment import foraging, slots
    from fly_reembodiment.motor import WalkingCommandReadout
    from fly_reembodiment.physics import FlyGymBody

    anchor = read_anchor(anchor_path)
    config = trial_settings(arm, seed, bearing, anchor, smoke=smoke)
    if equivalence:
        config |= {"malecns_mirror_all_orns": None, "max_duration_s": 1.0}
    if smoke or equivalence:
        if output.resolve().is_relative_to(RESULTS) or slots._free_gb() < 18:
            raise ValueError("Smoke and equivalence require scratch output and at least 18 GiB available")
    else:
        require_equivalence()
    native_brain = foraging.make_brain
    native_recorder = foraging.RunRecorder
    native_read = WalkingCommandReadout.read
    native_run = foraging.run_food_seeking
    brain = body = None
    rrn_positions = []
    receptor_positions = {}
    request = command_hz = None

    def make_brain(settings, dataset, extra_readouts=()):
        nonlocal brain
        brain, circuit = native_brain(settings, dataset, extra_readouts=extra_readouts)
        positions = {cell: i for i, cell in enumerate(brain.neuron_ids)}
        rrn_positions.extend(positions[cell] for cell in RRN.values())
        if config.get("malecns_mirror_all_orns"):
            table = brain.mirrored_orn_annotations
            receptor_positions["orn_spikes"] = sided_positions(
                brain, table, table.cell_type.str.startswith("ORN_", na=False)
            )
            receptor_positions["dm1_spikes"] = sided_positions(
                brain, table, table.cell_type.eq("ORN_DM1")
            )
        return brain, circuit

    def read_speed(decoder, rates, context):
        nonlocal request, command_hz
        result = native_read(decoder, rates, context)
        request, command_hz = result["forward"], decoder.filtered
        return result

    def make_body(**kwargs):
        nonlocal body
        body = FlyGymBody(**kwargs)
        return body

    def run_food(settings, folder, dataset):
        return native_run(settings, folder, dataset, body_factory=make_body)

    class Recorder(native_recorder):
        def append(self, row):
            if request is None or not math.isclose(row["command_hz"], command_hz, abs_tol=0.005001):
                raise ValueError("Native walking-command telemetry is missing or inconsistent")
            for field, groups in receptor_positions.items():
                row[field] = [int(brain.last_all_counts[groups[side]].sum()) for side in SIDES]
            super().append(row | {
                "command_hz_exact": command_hz,
                "forward_request": request,
                "roadrunner_spikes": [int(brain.last_all_counts[i]) for i in rrn_positions],
                "labellum_on_sugar": row["labellum_on_food"] and config["tastant"] in ("sugar", "both"),
                "body_qpos": body.sim.mj_data.qpos.tolist(),
            })

    started = time.perf_counter()
    gate = None if smoke or equivalence else staggered_start()
    with (patch.object(foraging, "make_brain", make_brain),
          patch.object(foraging, "RunRecorder", Recorder),
          patch.object(foraging, "run_food_seeking", run_food),
          patch.object(WalkingCommandReadout, "read", read_speed)):
        pilot.run_trial("no-yaw" if arm == "no_yaw" else arm, seed, bearing, output,
                        config=config, max_concurrent=1 if smoke or equivalence else 3, min_free_gb=18,
                        log_leg_spikes=True, slot_gate=gate)
    elapsed = time.perf_counter() - started
    trace = output / "trace.jsonl"
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    duration = config["max_duration_s"]
    if len(rows) != round(duration / config["coupling_s"]):
        raise ValueError("Unexpected Stage C trace length")
    if arm == "no_yaw" and any(row[key][0] != row[key][1]
                               for row in rows for key in ("drive", "decided_drive")):
        raise ValueError("Yaw was not disconnected")
    write_json(output / "complete.json", {
        "kind": "SMOKE" if smoke else "EQUIVALENCE" if equivalence else "stage_c",
        "arm": arm, "seed": seed, "bearing": bearing,
        "simulated_s": duration, "rows": len(rows), "wall_s": elapsed,
        "wall_s_per_simulated_s": elapsed / duration,
        "anchor_sha256": sha256(anchor_path.read_bytes()).hexdigest(),
        "trace_sha256": sha256(trace.read_bytes()).hexdigest(),
        "readouts": ["command_hz", "command_hz_exact", "forward_request", "roadrunner_spikes",
                     "labellum_on_sugar", "body_qpos"],
    })


EQUIVALENCE = RESULTS.parent / "equivalence.json"
REFERENCE = ANCHOR_ROOT / "results/walk/active-24208-left/trace.jsonl"


def require_equivalence():
    from support import model_source

    gate = load_json(EQUIVALENCE)
    if gate != equivalence_evidence(model_source()):
        raise ValueError("Stage C requires the passing mirror-off trace gate for this build")
    return gate


def equivalence_evidence(source):
    reference_hash = sha256(REFERENCE.read_bytes()).hexdigest()
    completion = load_json(REFERENCE.with_name("complete.json"))
    if reference_hash != completion["trace_sha256"] or completion["anchor_sha256"] != ANCHOR_SHA256:
        raise ValueError("The saved mirror-off trial does not match its completion record")
    return {"verdict": "PASS", "rows": 50, "anchor_sha256": ANCHOR_SHA256,
            "model_source_sha256": source, "reference_trace_sha256": reference_hash}


def run_equivalence():
    from tempfile import TemporaryDirectory

    from support import model_source

    EQUIVALENCE.unlink(missing_ok=True)
    evidence = equivalence_evidence(model_source())
    with TemporaryDirectory(prefix="equivalence-", dir=RESULTS.parent) as scratch:
        output = Path(scratch) / "active-24208-left"
        run_trial("active", 24208, "left", ANCHOR_PATH, output, equivalence=True)
        actual = (output / "trace.jsonl").read_bytes().splitlines()
        expected = REFERENCE.read_bytes().splitlines()[:evidence["rows"]]
        if len(actual) != evidence["rows"] or len(expected) != evidence["rows"]:
            raise ValueError("Expected exactly 50 rows from the first 1.0 s")
        for index, (new, saved) in enumerate(zip(actual, expected, strict=True), 1):
            if new != saved:
                raise ValueError(f"Mirror-off trace differs from the saved trial at row {index}")
    write_json(EQUIVALENCE, evidence)
    print("Equivalence PASS (50 identical trace rows)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_subparsers(dest="action", required=True)
    action.add_parser("list")
    action.add_parser("equivalence")
    for name in ("run", "smoke"):
        command = action.add_parser(name)
        command.add_argument("arm", choices=ARMS)
        if name == "run":
            command.add_argument("seed", type=int, choices=SEEDS)
            command.add_argument("bearing", choices=BEARINGS)
        command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "list":
        for trial in trials():
            print(*trial)
        return
    os.chdir(ROOT)
    if args.action == "equivalence":
        run_equivalence()
        return
    smoke = args.action == "smoke"
    run_trial(args.arm, SMOKE_SEED if smoke else args.seed, "left" if smoke else args.bearing,
              ANCHOR_PATH, args.output.resolve(), smoke=smoke)


if __name__ == "__main__":
    main()
