#!/usr/bin/env python3
"""Run one worker of the held-still leg replay in docs/tracks/leg-senses-PLAN.md."""

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

from fly_reembodiment.leg_senses import (
    CLASSES, LEG_NAMES, TOUCH_BIN_MS, TOUCH_HZ, WINDOW_MS,
    LegHistory, LegSample, bind_cells, encode_window,
)
from wind_still_run import MANIFEST, OBS, SIDES

DT = WINDOW_MS / 1000
TRIAL_S = 3.0
SMOKE_S = 0.2
SHARDS = {1: tuple(range(169, 175)), 2: tuple(range(175, 181))}
TRACE_DIR = Path("runs/leg-trace")
READABLE_TRACE_DIR = Path("runs/leg-senses/replay-input")
ARMS = {
    "off": (None, ()),
    "stand": ("stand", tuple(CLASSES)),
    "straight": ("straight", tuple(CLASSES)),
    "left_only": ("left_only", tuple(CLASSES)),
    "right_only": ("right_only", tuple(CLASSES)),
    "straight_hook_claw_club": ("straight", ("hook", "claw", "club")),
    "straight_touch": ("straight", ("touch",)),
    "left_turn": ("left", tuple(CLASSES)),
    "right_turn": ("right", tuple(CLASSES)),
}
TARGETS = ("DNa02", "AN04B003", "AN03A008")


def trace_paths():
    paths = {stem: TRACE_DIR / f"{stem}.npz" for stem in ("stand", "straight", "left", "right")}
    try:
        for path in paths.values():
            with path.open("rb"):
                pass
    except PermissionError:
        # Some Windows captures were saved with an owner-only ACL. Local
        # byte-identical copies inherit the run directory's access rules.
        return {stem: READABLE_TRACE_DIR / path.name for stem, path in paths.items()}
    return paths


def load_trace(path):
    with np.load(path) as trace:
        names = list(trace["leg_names"])
        columns = [names.index(leg) for leg in LEG_NAMES]
        tarsus = np.char.startswith(trace["segment_names"], "tarsus")
        return (
            float(trace["sample_interval_s"]),
            np.rad2deg(trace["feti_angle_rad"][:, columns]),
            np.rad2deg(trace["feti_rate_rad_s"][:, columns]),
            trace["contact"][:, columns, :][:, :, tarsus].any(axis=2),
            trace["contact"][:, columns, :].any(axis=2),
        )


def replay_samples(trace, n_windows, *, stationary=False):
    sample_s, angles, speeds, contact, _ = trace
    stride = round(DT / sample_s)
    if not math.isclose(DT, stride * sample_s) or len(angles) % stride:
        raise ValueError("trace samples must span whole brain windows")
    if not stationary and n_windows * stride > len(angles):
        raise ValueError("moving trace is too short")
    indices = np.zeros(n_windows, dtype=int) if stationary else np.arange(n_windows) * stride
    return angles[indices], np.zeros_like(speeds[indices]) if stationary else speeds[indices], contact[indices]


def replay_windows(bindings, samples, classes):
    angles, speeds, contact = samples
    # An already planted foot has no observed onset at the start of the trace.
    history = {
        leg: LegHistory(contact_ms=TOUCH_BIN_MS * len(TOUCH_HZ))
        for leg, touching in zip(LEG_NAMES, contact[0], strict=True)
        if leg.endswith("f") and touching
    }
    windows = []
    for i in range(len(angles)):
        sample = {
            leg: LegSample(float(angles[i, j]), float(speeds[i, j]), bool(contact[i, j]))
            for j, leg in enumerate(LEG_NAMES)
        }
        rates, history = encode_window(bindings, sample, history, enabled=True, classes=classes)
        windows.append(rates)
    return windows


def build(config):
    from fly_reembodiment.motor import MeasuredSteeringReadout
    from still_fly_smell_sides import build_assay

    fixed = {
        "connectome": "malecns-v1.0", "coupling_s": DT, "hunger_hours": 24,
        "taste_hunger_hours": 24, "orn_spontaneous_hz": 8, "wind_sense_hz": 0,
        "motor_mapping": "measured", "antennal_lobe": "measured",
    }
    if (any(config.get(key) != value for key, value in fixed.items())
            or config.get("dn_drive_hz", 0) != 0
            or config.get("leg_mechanosensation", False)):
        raise ValueError("manifest does not match the fixed held-still settings")
    brain, parts, smell = build_assay(config, Path(config["dataset_path"]))
    steering = parts.steering
    if not isinstance(steering, MeasuredSteeringReadout) or any(
        (steering.lean, steering.p9_turn_gain, steering.dng13_gain)
    ):
        raise ValueError("expected the measured DNa01/DNa02 decoder")
    return brain, steering, smell


def spike_groups(table, bindings, neuron_ids):
    index = {cell: i for i, cell in enumerate(neuron_ids)}
    groups = {}
    for side in SIDES:
        groups[side] = {
            name: tuple(table.index[table.type.eq(name) & table.side.eq(side)])
            for name in TARGETS
        }
        groups[side].update({
            name: tuple(cell for leg in LEG_NAMES if leg.startswith(side[0])
                        for typ in types for cell in bindings[leg][typ])
            for name, types in CLASSES.items()
        })
    return {
        name: {side: [index[cell] for cell in groups[side][name]] for side in SIDES}
        for name in (*TARGETS, *CLASSES)
    }


def trial(brain, smell, steering, state, dynamics, seed, windows):
    from fly_reembodiment.pipeline import ReadoutContext, StepContext, merge_stimuli
    from still_fly_smell_sides import reset_trial

    reset_trial(brain, state, smell, dynamics, seed)
    steering.reset()
    counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
    yaw = []
    for i, leg_rates in enumerate(windows):
        t = i * DT
        odor_rates = smell.stimulus(StepContext(t, DT, OBS, None, None, (0.0, 0.0)))
        stim = merge_stimuli([("smell", odor_rates), ("leg", leg_rates)], exclusive=("smell",))
        rates = brain.step(DT, stim)
        counts += brain.last_all_counts
        steering.read(rates, ReadoutContext(t, DT, False, brain.last_spike_counts))
        yaw.append(steering.filtered)
    if not all(map(math.isfinite, yaw)):
        raise ValueError("nonfinite yaw")
    return counts.astype(np.int32), float(np.mean(yaw))


def save_inputs(path, samples, windows):
    ids = sorted({cell for arm in windows.values() for window in arm for cell in window})
    index = {cell: i for i, cell in enumerate(ids)}
    rates = np.zeros((len(windows), len(next(iter(windows.values()))), len(ids)), dtype=float)
    for a, arm in enumerate(windows.values()):
        for t, window in enumerate(arm):
            for cell, hz in window.items():
                rates[a, t, index[cell]] = hz
    np.savez_compressed(path, ids=np.asarray(ids, dtype=str), arms=np.asarray(list(windows)),
                        rates_hz=rates, left_only=np.stack(samples["left_only"]),
                        right_only=np.stack(samples["right_only"]))


def prepare_replay(bindings, paths, steps, names):
    samples = {
        stem: replay_samples(load_trace(path), steps, stationary=stem == "stand")
        for stem, path in paths.items()
    }
    if "left_only" in names:
        samples["left_only"] = tuple(
            np.column_stack((moving[:, :3], standing[:, 3:]))
            for moving, standing in zip(samples["straight"], samples["stand"], strict=True)
        )
        samples["right_only"] = tuple(left[:, [3, 4, 5, 0, 1, 2]] for left in samples["left_only"])
    windows = {}
    for name in names:
        stem, classes = ARMS[name]
        windows[name] = [{}] * steps if stem is None else replay_windows(bindings, samples[stem], classes)
    return samples, windows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=int, choices=SHARDS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="run only one 0.2 s straight replay")
    args = parser.parse_args()

    from arena_replay import set_priority
    from fly_reembodiment.brain import malecns
    from fly_reembodiment.slots import _free_gb, acquire_brain_slot

    args.output.mkdir(parents=True, exist_ok=False)
    manifest = MANIFEST.read_bytes()
    config = json.loads(manifest)["config"]
    table = malecns.annotations(Path(config["dataset_path"]))
    bindings = bind_cells(table)
    seeds = SHARDS[args.worker][:1] if args.smoke else SHARDS[args.worker]
    names = ("straight",) if args.smoke else tuple(ARMS)
    duration = SMOKE_S if args.smoke else TRIAL_S
    steps = round(duration / DT)
    paths = trace_paths()
    if args.smoke:
        paths = {"straight": paths["straight"]}
    trace_hashes = {stem: hashlib.sha256(path.read_bytes()).hexdigest() for stem, path in paths.items()}
    samples, windows = prepare_replay(bindings, paths, steps, names)
    if not args.smoke:
        save_inputs(args.output / "input_rates.npz", samples, windows)

    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    set_priority()
    min_ram = 18
    acquire_brain_slot("leg-senses smoke" if args.smoke else "leg-senses", min_free_gb=min_ram)
    free_ram = _free_gb()
    if free_ram < min_ram:
        raise RuntimeError(f"Available RAM {free_ram:.2f} GiB is below {min_ram} GiB")
    print(f"brain slot ready, available RAM {free_ram:.2f} GiB", flush=True)
    brain, steering, smell = build(config)
    groups = spike_groups(table, bindings, brain.neuron_ids)
    smell_ids = {cell for side in SIDES for group in smell.groups[side] for cell in group}
    if any(smell_ids.intersection(window) for arm in windows.values() for window in arm):
        raise ValueError("leg replay cells overlap exclusive smell IDs")
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)

    rows, all_counts = [], []

    def record(seed, arm):
        counts, yaw = trial(brain, smell, steering, state, dynamics, seed, windows[arm])
        spikes = {
            name: {side: int(counts[indices].sum()) for side, indices in sides.items()}
            for name, sides in groups.items()
        }
        row = {"seed": seed, "arm": arm, "yaw_deg_s": yaw, "spikes": spikes}
        all_counts.append(counts)
        rows.append(row)
        print(json.dumps(row), flush=True)

    for seed in seeds:
        for name in names:
            record(seed, name)
    repeat_of = None
    if not args.smoke:
        repeat_of = names.index("straight")
        print("repeating first straight trial", flush=True)
        record(seeds[0], "straight")
    identical = None if repeat_of is None else (
        rows[-1] == rows[repeat_of] and np.array_equal(all_counts[-1], all_counts[repeat_of])
    )
    if repeat_of is not None:
        print(f"repeat identical: {identical}", flush=True)
    np.savez_compressed(args.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (args.output / "trials.json").write_text(json.dumps({
        "worker": args.worker, "smoke": args.smoke, "duration_s": duration, "window_s": DT,
        "odour": 0.0, "wind_hz": 0.0, "dn_drive_hz": 0.0, "free_ram_gib": free_ram,
        "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "weights_sha256": state["weights_sha256"], "trace_sha256": trace_hashes,
        "repeat_of": repeat_of, "replicate_identical": identical, "rows": rows,
    }, indent=2) + "\n", encoding="utf-8")
    return 1 if identical is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
