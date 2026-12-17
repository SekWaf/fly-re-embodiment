"""Measure Stage A with the original food-free gait and the registered path metric."""

import argparse
from contextlib import contextmanager
import math
from pathlib import Path
import time
from unittest.mock import patch

from support import LEG_MANIFEST, RESULTS, ROOT, fingerprint, load_json, model_source, stats, write_json

ORIGINAL = ROOT / "runs/brain-feeding/native-continuation"
DRIVES = (*[i / 40 for i in range(13)], 0.35, 0.40, 0.43)
SEEDS = (1, 2, 3)  # The original sweep records one seed (0), so use the plan's fallback triple.
DT = 0.020
DURATION = 4.0
SETTLE = 1.0


def sources():
    return [fingerprint(path) for path in (
        LEG_MANIFEST, ORIGINAL / "calibrate_small_gait_commands.py",
        ORIGINAL / "small-gait-command-envelope.json", ORIGINAL / "forward_gait_calibration.py",
        ORIGINAL / "sapkal-fig3-walking-summary.json",
        Path(__file__),
    )]


@contextmanager
def body_for(seed, curves):
    from fly_reembodiment.physics import FlyGymBody

    config = load_json(LEG_MANIFEST)["config"]
    with FlyGymBody(
        seed=seed, proboscis=config["proboscis"], head_aim=config["neural_neck_pitch"],
        anatomical_hinge=config["proboscis_anatomical_hinge"],
        spawn_yaw_deg=config["spawn_yaw_deg"], reflected_stride_curves=curves,
    ) as body:
        if config["leg_mechanosensation"]:
            body.enable_leg_sampling()
        yield body


def stride_curves():
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides

    with FlyGymBody() as body:
        return fit_reflected_strides(body)


def measure(drive, seed, curves):
    with body_for(seed, curves) as body:
        previous = body.observe().position_mm[:2]
        path = 0.0
        for index in range(round(DURATION / DT)):
            body.advance(DT, (drive, drive))
            current = body.observe().position_mm[:2]
            if index >= round(SETTLE / DT):
                path += math.dist(previous, current)
            previous = current
        return path / (DURATION - SETTLE)


def extend_curve(original, measurements):
    drives = list(original["actuator_drive"])
    speeds = list(original["speed_mm_s"])
    for record in measurements:
        drive, speed = record["drive"], record["speed_mm_s"]["mean"]
        if drive <= drives[-1]:
            continue
        if speed <= speeds[-1]:
            break
        drives.append(drive)
        speeds.append(speed)
    return {"actuator_drive": drives, "speed_mm_s": speeds}


def run(output):
    if output.exists():
        return  # anchor.py verifies the complete registered measurement before using it.
    provenance, source = sources(), model_source()
    curves = stride_curves()
    measurements = [
        {"drive": drive, "speed_mm_s": stats(measure(drive, seed, curves) for seed in SEEDS)}
        for drive in DRIVES
    ]
    original = load_json(LEG_MANIFEST)["config"]["native_forward_curve"]
    write_json(output, {
        "stage": "A", "seeds": list(SEEDS), "duration_s": DURATION, "settle_s": SETTLE,
        "coupling_s": DT, "speed_measure": "horizontal thorax path length from 1 to 4 s / 3 s",
        "provenance": provenance, "model_source_sha256": source,
        "original_curve": original, "measurements": measurements,
        "native_forward_curve": extend_curve(original, measurements),
    })


def smoke(output):
    from fly_reembodiment import slots, stride_geometry

    if slots._free_gb() < 18:
        raise RuntimeError("Smoke requires 18 GiB available")
    started = time.perf_counter()
    drive = (0.43, 0.43)
    observed = set()
    oscillator = set()
    step = stride_geometry.reflected_stride_step

    def record_controller(controller, curves, request, observation):
        observed.add(tuple(map(float, request)))
        return step(controller, curves, request, observation)

    with body_for(SEEDS[0], stride_curves()) as body:
        initial = body.observe().position_mm[:2]
        cpg_step = body.controller.cpg_network.step

        def record_cpg(*args, **kwargs):
            oscillator.add(tuple(map(float, body.controller.cpg_network.intrinsic_amps)))
            return cpg_step(*args, **kwargs)

        with patch.object(stride_geometry, "reflected_stride_step", record_controller), \
                patch.object(body.controller.cpg_network, "step", record_cpg):
            for _ in range(round(0.2 / DT)):
                body.advance(DT, drive)
        final = body.observe().position_mm[:2]
    if observed != {drive}:
        raise ValueError(f"Body controller received unexpected commands: {observed}")
    if oscillator != {(drive[0],) * 6}:
        raise ValueError(f"Unexpected CPG amplitudes: {oscillator}")
    write_json(output, {"kind": "SMOKE", "seed": SEEDS[0], "simulated_s": 0.2,
                        "controller_commands": sorted(observed), "cpg_amplitudes": sorted(oscillator),
                        "net_displacement_mm": math.dist(initial, final),
                        "wall_s": time.perf_counter() - started})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke-output", type=Path)
    args = parser.parse_args()
    if args.smoke_output:
        smoke(args.smoke_output)
    else:
        run(RESULTS / "body_curve.json")
