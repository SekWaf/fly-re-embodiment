"""Controlled sensory-neural-motor co-simulation with one-window causal delay."""

import hashlib
import json
import math
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from .control import AntennaProbe, GroomingDecoder, PopulationEncoder
from .interfaces import MotorCommand
from .recording import RunRecorder, plot_trace, write_json

MODES = ("connectome", "baseline", "shuffled", "silenced", "sham")


def validate_config(config: dict):
    if config.get("mode") not in MODES:
        raise ValueError(f"mode must be one of {MODES}; no fallback exists")
    if not isinstance(config.get("full_brain", False), bool):
        raise TypeError("full_brain must be boolean")
    for key in ("duration_s", "coupling_s", "rate_hz", "probe_radius_mm"):
        if not math.isfinite(config[key]) or config[key] <= 0:
            raise ValueError(f"{key} must be finite and positive")
    duration, coupling = config["duration_s"], config["coupling_s"]
    if not math.isclose(round(duration / coupling) * coupling, duration, abs_tol=1e-10):
        raise ValueError("Duration must be an integer multiple of coupling_s")
    if not math.isclose(round(coupling / 0.0001) * 0.0001, coupling, abs_tol=1e-10):
        raise ValueError("coupling_s must align with 0.1 ms brain and physics ticks")
    if not 0 <= config["onset_s"] < config["offset_s"] <= duration:
        raise ValueError("Invalid stimulus interval")
    if config["input_mode"] not in {"replay", "probe"}:
        raise ValueError("input_mode must be replay or probe")


def run_experiment(config: dict, output: Path, dataset: Path):
    from .brain import FlyWireBrain
    from .physics import FlyGymBody

    validate_config(config)
    config = dict(config)
    circuit_path = Path(config["circuit"])
    circuit_bytes = circuit_path.read_bytes()
    circuit = json.loads(circuit_bytes)
    config["circuit_sha256"] = hashlib.sha256(circuit_bytes).hexdigest()
    config["dataset_path"] = str(dataset)
    config["neural_scope"] = "full_brain" if config.get("full_brain", False) else "induced_subgraph"
    config["timing"] = (
        "sense at t; neural window [t,t+dt); decoded command applies to body [t+dt,t+2dt)"
    )
    config["motor_primitive"] = (
        "hand-designed 4Hz foreleg pitch exercise; not natural grooming reconstruction"
    )
    config["sensory_encoding"] = (
        "manual intensity-to-Poisson CE population drive, not mechanotransduction"
    )
    config["biological_connectivity"] = config["mode"] in {"connectome", "silenced", "sham"}
    recorder = RunRecorder(output, config)
    write_json(output / "circuit.json", circuit)
    rows = []
    start = time.perf_counter()
    try:
        mode = config["mode"]
        brain = None
        if mode != "baseline":
            brain = FlyWireBrain(
                dataset,
                circuit["readout_ids"],
                neuron_ids=None if config.get("full_brain", False) else circuit["neuron_ids"],
                seed=config["seed"],
                shuffled_seed=config["shuffle_seed"] if mode == "shuffled" else None,
                codegen_target=config["codegen_target"],
            )
            if mode == "silenced":
                brain.silence(config["silence_ids"])
            if config.get("full_brain", False):
                write_json(
                    output / "circuit.json",
                    dict(
                        circuit,
                        extraction_applied=False,
                        executed_neuron_ids="all neurons in pinned source",
                        executed_neuron_count=brain.metadata["neuron_count"],
                        executed_edge_count=brain.metadata["edge_count"],
                        note="The embedded subset recipe supplies input/readout identities only; its neuron subset is not applied.",
                    ),
                )
        encoder = PopulationEncoder(circuit["input_ids"], config["rate_hz"])
        decoder = GroomingDecoder(
            config["decoder_ids"],
            config["decoder_threshold_hz"],
            config["decoder_scale_hz"],
            config["decoder_tau_s"],
        )
        dt = config["coupling_s"]
        brain_wall_s = 0.0
        body_wall_s = 0.0
        with FlyGymBody(seed=config["seed"], render=config["video"]) as body:
            initial = body.observe()
            initial_joints = np.asarray(body.foreleg_angles())
            probe = AntennaProbe(
                initial.antenna_left_mm,
                config["probe_radius_mm"],
                config["onset_s"],
                config["offset_s"],
            )
            setup_s = time.perf_counter() - start
            pending = MotorCommand()
            loop_start = time.perf_counter()
            for idx in range(round(config["duration_s"] / dt)):
                obs = body.observe()
                if config["input_mode"] == "probe":
                    sensed = probe.observe(obs)
                else:
                    on = config["onset_s"] <= idx * dt < config["offset_s"]
                    sensed = replace(obs, touch_left=float(on), touch_right=0.0)
                stimulus = encoder.encode(sensed)
                if mode == "sham":
                    stimulus = {i: 0.0 for i in stimulus}
                neural_start = time.perf_counter()
                if brain is None:
                    rates = {}
                    # Baseline intentionally bypasses the brain, labeled in every run.
                    strength = max(sensed.touch_left, sensed.touch_right)
                    decoded = MotorCommand(
                        behavior="groom" if strength else "hold", groom_strength=strength
                    )
                else:
                    rates = brain.step(dt, stimulus)
                    decoded = decoder.decode(rates, dt)
                brain_wall_s += time.perf_counter() - neural_start
                body_start = time.perf_counter()
                body.advance_command(dt, pending)
                body_wall_s += time.perf_counter() - body_start
                after = body.observe()
                row = {
                    **asdict(after),
                    "input_time_s": idx * dt,
                    "touch": [sensed.touch_left, sensed.touch_right],
                    "stimulus_rate_hz": max(stimulus.values(), default=0),
                    "rates_hz": rates,
                    "spike_counts": brain.last_spike_counts if brain else {},
                    "drive": [pending.left, pending.right],
                    "behavior": pending.behavior,
                    "groom_strength": pending.groom_strength,
                    "decoded_groom_strength": decoded.groom_strength,
                    "filtered_dn_hz": decoder.filtered_hz if brain else None,
                    "foreleg_angles_rad": body.foreleg_angles(),
                    "brain_time_s": brain.time_s if brain else None,
                }
                recorder.append(row)
                rows.append(row)
                pending = decoded
            loop_wall_s = time.perf_counter() - loop_start
            if config["video"]:
                body.save_video(
                    output / "body.mp4",
                    rows=rows,
                    label=mode,
                    readout_labels=circuit["readout_labels"],
                )
            final = body.observe()
        active = [r for r in rows if r["groom_strength"] > 0]
        neural_latencies = {}
        for n in circuit["readout_ids"]:
            spikes = [
                r
                for r in rows
                if r["rates_hz"].get(n, 0) > 0 and r["input_time_s"] >= config["onset_s"]
            ]
            neural_latencies[n] = spikes[0]["time_s"] - config["onset_s"] if spikes else None
        metrics = {
            "simulated_s": config["duration_s"],
            "setup_wall_s": setup_s,
            "loop_wall_s": loop_wall_s,
            "brain_wall_s": brain_wall_s,
            "body_wall_s": body_wall_s,
            "real_time_factor": config["duration_s"] / loop_wall_s,
            "neural_real_time_factor": config["duration_s"] / brain_wall_s if brain else None,
            "render_included_in_loop_timing": config["video"],
            "displacement_mm": (np.asarray(final.position_mm) - initial.position_mm).tolist(),
            "yaw_change_rad": float(
                np.unwrap([initial.yaw_rad] + [r["yaw_rad"] for r in rows])[-1] - initial.yaw_rad
            ),
            "upright_fraction": float(np.mean([r["upright_cosine"] > 0.5 for r in rows])),
            "motor_active_fraction": len(active) / len(rows),
            "motor_response_latency_s": active[0]["input_time_s"] - config["onset_s"]
            if active
            else None,
            "neural_latency_upper_bound_s": neural_latencies if brain else {},
            "latency_resolution_s": dt,
            "readout_spike_counts": {
                n: sum(r["spike_counts"].get(n, 0) for r in rows) for n in circuit["readout_ids"]
            }
            if brain
            else {},
            "max_foreleg_excursion_rad": float(
                np.max(np.abs(np.asarray([r["foreleg_angles_rad"] for r in rows]) - initial_joints))
            ),
            "success_definition": "at least one neural/baseline-selected foreleg command while upright; engineering selection only",
            "selection_success": bool(active) and all(r["upright_cosine"] > 0.5 for r in rows),
            "natural_grooming_or_autonomy_demonstrated": False,
        }
        plot_trace(
            output / "diagnostics.png",
            rows,
            f"{mode} — CE→aDN1; manual foreleg proxy ({config['input_mode']})",
        )
        recorder.finish(
            metrics,
            brain=brain.metadata if brain else None,
            sensory_provenance="body-dependent geometric probe"
            if config["input_mode"] == "probe"
            else "fixed replay; open-loop sensory control",
        )
        return metrics
    finally:
        recorder.close()


def compare(config: dict, output: Path, dataset: Path, seeds: list[int]):
    """Paired replay controls; neural seed varies, shuffled topology fixed by config."""
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Comparison requires distinct seeds")
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for seed in seeds:
        for mode in MODES:
            trial = dict(config, mode=mode, seed=seed, video=False, input_mode="replay")
            path = output / f"{mode}-seed{seed}"
            metrics = run_experiment(trial, path, dataset)
            results.append({"mode": mode, "seed": seed, **metrics})
            write_json(output / "summary.json", {"status": "incomplete", "trials": results})
            print(
                json.dumps(
                    {
                        "event": "trial_complete",
                        "mode": mode,
                        "seed": seed,
                        "selection_success": metrics["selection_success"],
                    }
                ),
                flush=True,
            )
    summary = {
        "status": "complete",
        "trials": results,
        "seeds": seeds,
        "shuffle_seed": config["shuffle_seed"],
        "input_mode": "identical replay",
        "limitation": "small pilot, one fixed shuffled topology, engineered decoder/primitive; no statistical significance or natural behavior claim",
        "selection_success_rate": {
            m: float(np.mean([r["selection_success"] for r in results if r["mode"] == m]))
            for m in MODES
        },
    }
    write_json(output / "summary.json", summary)
    return summary
