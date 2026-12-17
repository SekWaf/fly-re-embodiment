#!/usr/bin/env python3
"""Run one worker of the held-still straight-trace touch-strength sweep."""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from fly_reembodiment.leg_senses import CLASSES, bind_cells
from leg_senses_run import (
    DT, MANIFEST, SHARDS, SIDES, SMOKE_S, TRIAL_S, build, load_trace,
    replay_samples, replay_windows, spike_groups, trace_paths, trial,
)

SCALES = (0.0, 0.1, 0.25, 0.5, 1.0)
REPEAT_K = 1.0


def scale_touch(windows, touch_ids, k):
    if k == 1.0:
        return windows
    return [
        {cell: hz * k if cell in touch_ids else hz
         for cell, hz in window.items() if k or cell not in touch_ids}
        for window in windows
    ]


def save_rates(path, windows):
    ids = sorted({cell for window in windows[1.0] for cell in window})
    columns = {cell: i for i, cell in enumerate(ids)}
    rates = np.zeros((len(windows), len(windows[1.0]), len(ids)))
    for level, arm in enumerate(windows.values()):
        for step, window in enumerate(arm):
            for cell, hz in window.items():
                rates[level, step, columns[cell]] = hz
    np.savez_compressed(path, ids=np.asarray(ids, dtype=str), scales=list(windows), rates_hz=rates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", type=int, choices=SHARDS, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="run one 0.2 s replay at k=1")
    args = parser.parse_args()

    from arena_replay import set_priority
    from fly_reembodiment.brain import malecns
    from fly_reembodiment.slots import _free_gb, acquire_brain_slot

    min_ram = 18
    if args.smoke and _free_gb() < min_ram:
        raise RuntimeError("Smoke requires at least 18 GiB available")

    manifest = MANIFEST.read_bytes()
    config = json.loads(manifest)["config"]
    trace_path = trace_paths()["straight"]
    duration = SMOKE_S if args.smoke else TRIAL_S
    samples = replay_samples(load_trace(trace_path), round(duration / DT))
    table = malecns.annotations(Path(config["dataset_path"]))
    bindings = bind_cells(table)
    touch_ids = {cell for leg in bindings.values() for cell in leg["SNta29"]}
    full_windows = replay_windows(bindings, samples, CLASSES)
    seeds = SHARDS[args.worker][:1] if args.smoke else SHARDS[args.worker]
    scales = (1.0,) if args.smoke else SCALES
    windows = {k: scale_touch(full_windows, touch_ids, k) for k in scales}

    args.output.mkdir(parents=True, exist_ok=False)
    if not args.smoke:
        save_rates(args.output / "input_rates.npz", windows)
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    set_priority()
    acquire_brain_slot("leg-touch-sweep smoke" if args.smoke else "leg-touch-sweep",
                       min_free_gb=min_ram)
    free_ram = _free_gb()
    if free_ram < min_ram:
        raise RuntimeError(f"Available RAM {free_ram:.2f} GiB is below {min_ram} GiB")
    print(f"brain slot ready, available RAM {free_ram:.2f} GiB", flush=True)
    brain, steering, smell = build(config)
    groups = spike_groups(table, bindings, brain.neuron_ids)
    smell_ids = {cell for side in SIDES for group in smell.groups[side] for cell in group}
    if any(smell_ids.intersection(window) for window in full_windows):
        raise ValueError("leg replay cells overlap exclusive smell IDs")
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)

    rows, all_counts = [], []

    def record(seed, k):
        counts, yaw = trial(brain, smell, steering, state, dynamics, seed, windows[k])
        spikes = {
            name: {side: int(counts[indices].sum()) for side, indices in sides.items()}
            for name, sides in groups.items()
        }
        row = {"seed": seed, "k": k, "yaw_deg_s": yaw, "spikes": spikes}
        rows.append(row)
        all_counts.append(counts)
        print(json.dumps(row), flush=True)

    for seed in seeds:
        for k in scales:
            record(seed, k)
    repeat_of = None
    identical = None
    if not args.smoke:
        repeat_of = scales.index(REPEAT_K)
        record(seeds[0], REPEAT_K)
        identical = rows[-1] == rows[repeat_of] and np.array_equal(
            all_counts[-1], all_counts[repeat_of]
        )
        print(f"repeat identical: {identical}", flush=True)

    np.savez_compressed(args.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (args.output / "trials.json").write_text(json.dumps({
        "worker": args.worker, "smoke": args.smoke, "duration_s": duration,
        "window_s": DT, "odour": 0.0, "wind_hz": 0.0, "dn_drive_hz": 0.0,
        "free_ram_gib": free_ram, "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        "weights_sha256": state["weights_sha256"],
        "trace_sha256": {"straight": hashlib.sha256(trace_path.read_bytes()).hexdigest()},
        "zero_touch_input": None if args.smoke else not any(
            touch_ids.intersection(window) for window in windows[0.0]
        ),
        "repeat_of": repeat_of, "replicate_identical": identical, "rows": rows,
    }, indent=2) + "\n", encoding="utf-8")
    return 1 if identical is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
