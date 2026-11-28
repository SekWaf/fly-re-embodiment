#!/usr/bin/env python3
"""Replay the receptor input of saved closed-loop runs, open loop, as recorded and
left/right mirrored, with the same random seed (diagnostic).

For each saved run (a folder with manifest.json and trace.jsonl) the brain is rebuilt
from the run's own configuration (same variants, same DN background drive) with a new
seed. The recorded per-step receptor rates (trace "stimulus_rate_hz", left and right)
drive the vinegar receptor neurons; dust, taste, sight and wind are left out. Saves
the per-step spike counts of the steering neurons DNa01/DNa02. Mirroring swaps the two
antennae; with the same seed the random input is shared, so the difference between the
two replays isolates the response to the left/right difference.

    uv run --frozen python scripts/replay_receptor_input.py RUN_FOLDER ... \\
        --seeds 30 31 --output runs/replay-input/part1
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from fly_reembodiment.foraging import DEFAULT_DATASET, make_steering

STEERING = {
    "DNa01 left": "720575940627787609",
    "DNa02 left": "720575940629327659",
    "DNa01 right": "720575940644438551",
    "DNa02 right": "720575940604737708",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=Path, nargs="+", help="closed-loop run folders")
    parser.add_argument("--seeds", type=int, nargs="+", required=True, help="one per run")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-steps", type=int, default=0, help="smoke tests: stop early")
    args = parser.parse_args()
    if len(args.seeds) != len(args.runs):
        parser.error("give one seed per run")
    args.output.mkdir(parents=True, exist_ok=False)
    report = []
    for run, seed in zip(args.runs, args.seeds, strict=True):
        config = json.loads((run / "manifest.json").read_text("utf-8"))["config"]
        if config.get("steering") != "brain":
            raise ValueError(f"{run} was not steered by the brain")
        config = dict(config, seed=seed)
        lines = (run / "trace.jsonl").read_text("utf-8").splitlines()
        rows = [json.loads(line) for line in lines if line.strip()]
        if args.max_steps:
            rows = rows[: args.max_steps]
        rates = np.array([r["stimulus_rate_hz"] for r in rows], dtype=float)
        odor = np.array([r["odor"] for r in rows], dtype=float)
        times = np.array([r["time_s"] for r in rows], dtype=float)
        dt = float(np.median(np.diff(times)))
        for mirror in (False, True):
            t0 = time.perf_counter()
            steering, _ = make_steering(config, DEFAULT_DATASET)
            brain = steering.brain
            counts = np.zeros((len(rates), len(STEERING)), dtype=np.int32)
            for k, (left, right) in enumerate(rates):
                if mirror:
                    left, right = right, left
                stimulus = dict.fromkeys(steering.input_ids["left"], float(left))
                stimulus.update(dict.fromkeys(steering.input_ids["right"], float(right)))
                if steering.dn_drive_hz > 0:
                    for side in ("left", "right"):
                        stimulus.update(
                            dict.fromkeys(steering.steering_ids[side], steering.dn_drive_hz)
                        )
                brain.step(dt, stimulus)
                counts[k] = [brain.last_spike_counts[i] for i in STEERING.values()]
            name = f"{run.name}-seed{seed}-{'mirror' if mirror else 'original'}"
            np.savez_compressed(
                args.output / f"{name}.npz", counts=counts, rates=rates, odor=odor, dt=dt
            )
            entry = {
                "run": run.name,
                "seed": seed,
                "mirror": mirror,
                "steps": len(rates),
                "dt_s": dt,
                "steering_spikes": dict(zip(STEERING, counts.sum(0).tolist(), strict=True)),
                "wall_s": time.perf_counter() - t0,
                "brain": brain.metadata.get("scaled_connections"),
            }
            report.append(entry)
            print(json.dumps({k: v for k, v in entry.items() if k != "brain"}), flush=True)
    (args.output / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
