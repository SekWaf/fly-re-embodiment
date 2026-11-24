"""Reproducible command-line demonstrations; connectome never falls back."""

import argparse
import itertools
import json
import math
import time
import tomllib
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .recording import RunRecorder, environment_metadata, plot_trace


def run_baseline(config: dict, output: Path):
    from .physics import FlyGymBody

    duration = float(config["duration_s"])
    coupling = float(config["coupling_s"])
    if (
        not math.isfinite(duration)
        or not math.isfinite(coupling)
        or min(duration, coupling) <= 0
        or not math.isclose(round(duration / coupling) * coupling, duration, abs_tol=1e-9)
    ):
        raise ValueError("Duration must be a positive integer multiple of coupling_s")
    schedule = config["schedule"]
    if not schedule or schedule[-1]["until_s"] < duration:
        raise ValueError("Schedule must cover the full duration")
    boundaries = [0.0] + [s["until_s"] for s in schedule]
    if any(not math.isfinite(v) for v in boundaries) or any(
        b <= a for a, b in itertools.pairwise(boundaries)
    ):
        raise ValueError("Schedule boundaries must strictly increase")
    for stage in schedule:
        if any(not math.isfinite(stage[k]) or abs(stage[k]) > 1.5 for k in ("left", "right")):
            raise ValueError("Schedule drives must be finite and in [-1.5, 1.5]")
    config = dict(config, mode="baseline", biological_connectivity=False)
    recorder = RunRecorder(output, config)
    start = time.perf_counter()
    rows = []
    try:
        with FlyGymBody(seed=config["seed"], render=config["video"]) as body:
            setup_s = time.perf_counter() - start
            initial = body.observe()
            loop_start = time.perf_counter()
            for idx in range(round(duration / coupling)):
                t = idx * coupling
                stage = next(s for s in schedule if t < s["until_s"] - 1e-12)
                drive = (float(stage["left"]), float(stage["right"]))
                body.advance(coupling, drive)
                obs = body.observe()
                row = {
                    **asdict(obs),
                    "drive": drive,
                    "touch": [0.0, 0.0],
                    "rates_hz": {},
                    "behavior": "baseline_scheduled_walk",
                    "input_time_s": t,
                }
                recorder.append(row)
                rows.append(row)
            loop_wall_s = time.perf_counter() - loop_start
            if config["video"]:
                body.save_video(output / "body.mp4", rows=rows, label="baseline - no brain")
            final = body.observe()
        metrics = {
            "simulated_s": duration,
            "setup_wall_s": setup_s,
            "loop_wall_s": loop_wall_s,
            "real_time_factor": duration / loop_wall_s,
            "displacement_mm": (np.array(final.position_mm) - initial.position_mm).tolist(),
            "yaw_change_rad": float(
                np.unwrap([initial.yaw_rad] + [r["yaw_rad"] for r in rows])[-1] - initial.yaw_rad
            ),
            "upright_fraction": float(np.mean([r["upright_cosine"] > 0.5 for r in rows])),
            "minimum_thorax_height_mm": min(r["position_mm"][2] for r in rows),
            "render_included_in_loop_timing": config["video"],
            "biological_result": False,
        }
        plot_trace(
            output / "diagnostics.png",
            rows,
            "M1 baseline — manually scheduled FlyGym hybrid controller",
        )
        recorder.finish(metrics)
        return metrics
    finally:
        recorder.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="Print installed versions and hardware platform")
    baseline = sub.add_parser("baseline", help="M1 walking/turning; no neural computation")
    baseline.add_argument("--config", type=Path, default=Path("configs/baseline.toml"))
    baseline.add_argument("--output", type=Path, required=True)
    baseline.add_argument("--no-video", action="store_true")
    for name in ("experiment", "compare"):
        command = sub.add_parser(
            name,
            help="Real circuit sensory-neural-body pilot"
            if name == "experiment"
            else "Paired replay controls",
        )
        command.add_argument("--config", type=Path, default=Path("configs/grooming.toml"))
        command.add_argument("--output", type=Path, required=True)
        command.add_argument(
            "--dataset",
            type=Path,
            default=Path.home() / ".cache/fly-reembodiment/data/flywire-v783",
        )
        command.add_argument("--no-video", action="store_true")
        command.add_argument(
            "--full-brain",
            action="store_true",
            help="Load every source neuron; slower CPU execution",
        )
        if name == "experiment":
            command.add_argument(
                "--mode", choices=("connectome", "baseline", "shuffled", "silenced", "sham")
            )
            command.add_argument("--input-mode", choices=("replay", "probe"))
        else:
            command.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    args = parser.parse_args(argv)
    if args.command == "doctor":
        print(json.dumps(environment_metadata(), indent=2))
        return 0
    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    if args.no_video:
        config["video"] = False
    if getattr(args, "full_brain", False):
        config["full_brain"] = True
    if args.command == "baseline":
        metrics = run_baseline(config, args.output)
    elif args.command == "experiment":
        from .experiment import run_experiment

        if args.mode:
            config["mode"] = args.mode
        if args.input_mode:
            config["input_mode"] = args.input_mode
        metrics = run_experiment(config, args.output, args.dataset.expanduser())
    else:
        from .experiment import compare

        metrics = compare(config, args.output, args.dataset.expanduser(), args.seeds)
    display = {k: v for k, v in metrics.items() if k != "trials"}
    print(
        json.dumps(
            {"event": "run_complete", "output": str(args.output), "metrics": display}, indent=2
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
