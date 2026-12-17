"""Run one registered Stage C trial or one separate 200 ms engineering smoke."""

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

from support import (HERE, RESULTS, ROOT, RRN, RRN_SOURCE, load_json, load_module, model_source,
                     staggered_start, write_json)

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
    }


def trials():
    return pilot.trials(SEEDS, ARMS)


def read_anchor(path, *, smoke):
    from anchor import read_frozen

    if not smoke:
        canonical = RESULTS / "anchor.json"
        if path.resolve() != canonical:
            raise ValueError("Stage C requires the canonical results/anchor.json")
        plan_copy = HERE / "anchor.json"
        if (canonical.read_bytes() != plan_copy.read_bytes()
                or canonical.with_suffix(".sha256").read_bytes() != plan_copy.with_suffix(".sha256").read_bytes()):
            raise ValueError("Canonical anchor or pin differs from the plan-path copy")
        return read_frozen(canonical)
    data = load_json(path)
    if data.get("kind") != "SMOKE" or RESULTS in path.resolve().parents:
        raise ValueError("Smoke requires a separately stored SMOKE anchor")
    return data


def run_trial(arm, seed, bearing, anchor_path, output, *, smoke=False):
    from fly_reembodiment import foraging, slots
    from fly_reembodiment.motor import WalkingCommandReadout
    from fly_reembodiment.physics import FlyGymBody

    anchor = read_anchor(anchor_path, smoke=smoke)
    if not smoke and anchor["stage_a"]["model_source_sha256"] != model_source():
        raise ValueError("Model source differs from the model used to calculate the frozen anchor")
    config = trial_settings(arm, seed, bearing, anchor, smoke=smoke)
    if smoke:
        if RESULTS in output.resolve().parents or slots._free_gb() < 18:
            raise ValueError("Smoke requires a separate output and at least 18 GiB available")
    native_brain = foraging.make_brain
    native_recorder = foraging.RunRecorder
    native_read = WalkingCommandReadout.read
    native_run = foraging.run_food_seeking
    brain = body = None
    rrn_positions = []
    request = command_hz = None

    def make_brain(settings, dataset, extra_readouts=()):
        nonlocal brain
        brain, circuit = native_brain(settings, dataset, extra_readouts=extra_readouts)
        positions = {cell: i for i, cell in enumerate(brain.neuron_ids)}
        rrn_positions.extend(positions[cell] for cell in RRN.values())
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
            super().append(row | {
                "command_hz_exact": command_hz,
                "forward_request": request,
                "roadrunner_spikes": [int(brain.last_all_counts[i]) for i in rrn_positions],
                "labellum_on_sugar": row["labellum_on_food"] and config["tastant"] in ("sugar", "both"),
                "body_qpos": body.sim.mj_data.qpos.tolist(),
            })

    started = time.perf_counter()
    gate = None if smoke else staggered_start()
    with (patch.object(foraging, "make_brain", make_brain),
          patch.object(foraging, "RunRecorder", Recorder),
          patch.object(foraging, "run_food_seeking", run_food),
          patch.object(WalkingCommandReadout, "read", read_speed)):
        pilot.run_trial("no-yaw" if arm == "no_yaw" else arm, seed, bearing, output,
                        config=config, max_concurrent=1 if smoke else 3, min_free_gb=18,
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
        "kind": "SMOKE" if smoke else "stage_c", "arm": arm, "seed": seed, "bearing": bearing,
        "simulated_s": duration, "rows": len(rows), "wall_s": elapsed,
        "wall_s_per_simulated_s": elapsed / duration,
        "anchor_sha256": sha256(anchor_path.read_bytes()).hexdigest(),
        "trace_sha256": sha256(trace.read_bytes()).hexdigest(),
        "readouts": ["command_hz", "command_hz_exact", "forward_request", "roadrunner_spikes",
                     "labellum_on_sugar", "body_qpos"],
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_subparsers(dest="action", required=True)
    action.add_parser("list")
    for name in ("run", "smoke"):
        command = action.add_parser(name)
        command.add_argument("arm", choices=ARMS)
        if name == "run":
            command.add_argument("seed", type=int, choices=SEEDS)
            command.add_argument("bearing", choices=BEARINGS)
        command.add_argument("--anchor", type=Path, default=RESULTS / "anchor.json", required=name == "smoke")
        command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "list":
        for trial in trials():
            print(*trial)
        return
    os.chdir(ROOT)
    smoke = args.action == "smoke"
    run_trial(args.arm, SMOKE_SEED if smoke else args.seed, "left" if smoke else args.bearing,
              args.anchor.resolve(), args.output.resolve(), smoke=smoke)


if __name__ == "__main__":
    main()
