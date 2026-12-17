"""Prepare or run one registered, headless steering pilot trial."""

import argparse
from contextlib import ExitStack, nullcontext
from dataclasses import asdict
import json
import math
import os
from pathlib import Path
import sys
from tempfile import gettempdir
from unittest.mock import patch

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "src/fly_reembodiment").is_dir())
MANIFEST = ROOT / "runs/hungry-pilot/active-24001/manifest.json"
SEEDS = tuple(range(24200, 24204))
ARMS = ("active", "blind", "no-yaw")
BEARINGS = ("left", "right", "ahead", "behind")
LEG_TELEMETRY = ("leg_spikes", "leg_input")
TRANSFORMS = {
    "left": ((0, 1), (1, 1)),
    "right": ((0, 1), (1, -1)),
    "ahead": ((1, 0), (1, -1)),
    "behind": ((1, 0), (-1, 1)),
}
SECONDS = 8
# The stock body's initial thorax pose (verified headlessly for every seed).
START_XY = (0.5531572900929689, -0.00012584738125560324)
START_YAW = 0.00002211075797167979
COS_YAW, SIN_YAW = math.cos(START_YAW), math.sin(START_YAW)


def to_world(xy, bearing, *, point=False):
    (i, j), (sx, sy) = TRANSFORMS[bearing]
    x, y = sx * xy[i], sy * xy[j]
    world_x, world_y = COS_YAW * x - SIN_YAW * y, SIN_YAW * x + COS_YAW * y
    if point:
        return world_x + START_XY[0], world_y + START_XY[1]
    return world_x, world_y


def to_canonical(xy, bearing, *, point=False):
    x, y = xy[:2]
    if point:
        x, y = x - START_XY[0], y - START_XY[1]
    local_x, local_y = COS_YAW * x + SIN_YAW * y, -SIN_YAW * x + COS_YAW * y
    (i, j), (sx, sy) = TRANSFORMS[bearing]
    result = [0.0, 0.0]
    result[i], result[j] = sx * local_x, sy * local_y
    return tuple(result)


def trial_settings(arm, seed, bearing):
    base = json.loads(MANIFEST.read_text(encoding="utf-8"))["config"]
    # Use the current runner's own provenance labels.
    for key in (
        "mode", "biological_connectivity", "neural_computation", "neural_scope",
        "steering_rule", "sensory_encoding", "forward_drive", "vision_encoding",
        "taste_encoding", "stationary_turn", "feeding_rule", "odor_model",
        "timing", "native_motor_timing", "food_meals_per_patch",
    ):
        base.pop(key, None)
    wind = to_world((0.0, -1.0), bearing)
    return base | {
        "benchmark_arm": arm,
        "steer_pilot_bearing": bearing,
        "seed": seed,
        "max_duration_s": SECONDS,
        "spawn_yaw_deg": 0.0,
        "wind_to_deg": math.degrees(math.atan2(wind[1], wind[0])),
        "foods_mm": [list(to_world((0.0, 12.0), bearing, point=True))],
        "keep_last_patch": True,
        "odor_blind": arm == "blind",
        "video": False,
    }


def trials(seeds=SEEDS, arms=ARMS):
    for index, seed in enumerate(seeds):
        for bearing_index, bearing in enumerate(BEARINGS):
            for offset in range(len(arms)):
                yield arms[(index + bearing_index + offset) % len(arms)], seed, bearing


def trial_name(arm, seed, bearing):
    return f"{arm}-{seed}-{bearing}"


class TransformedPlume:
    """Keep the native plume's random draws in canonical coordinates."""

    def __init__(self, canonical, bearing):
        self.canonical = canonical
        self.bearing = bearing

    @property
    def puffs(self):
        puffs = self.canonical.puffs.copy()
        puffs[:, 0], puffs[:, 1] = to_world(self.canonical.puffs.T, self.bearing, point=True)
        return puffs

    @property
    def wind_from_rad(self):
        angle = self.canonical.wind_from_rad
        x, y = to_world((math.cos(angle), math.sin(angle)), self.bearing)
        return math.atan2(y, x)

    def concentration(self, point):
        return self.canonical.concentration(to_canonical(point, self.bearing, point=True))

    def step(self, dt):
        self.canonical.step(dt)


def plume_for(config, food, index, make_plume):
    from dataclasses import replace

    canonical = make_plume(config, replace(food, x_mm=0.0, y_mm=12.0), -math.pi / 2, index)
    return TransformedPlume(canonical, config["steer_pilot_bearing"])


def setup_imports():
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "scripts"))
    os.environ["MPLBACKEND"] = "Agg"
    os.environ.setdefault("NUMBA_CACHE_DIR", str(Path(gettempdir()) / "fly-steer-pilot-numba"))


def run_trial(arm, seed, bearing, output, *, config=None, max_concurrent=2,
              min_free_gb=16, log_leg_spikes=False, slot_gate=None):
    if os.environ.get("FLY_BRAIN_SLOTS") == "0":
        raise ValueError("Real trials require the shared brain slots")
    os.environ["FLY_BRAIN_MAX_CONCURRENT"] = str(max_concurrent)
    if sys.platform == "win32":
        import psutil

        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)

    setup_imports()
    from brain_food_benchmark import disconnected
    from fly_reembodiment import foraging, slots
    from fly_reembodiment.brain import malecns
    from fly_reembodiment.motor import MeasuredSteeringReadout

    if config is None:
        config = trial_settings(arm, seed, bearing)
    foraging.validate_food_config(config)
    dataset = Path(config["dataset_path"])
    if output.exists():
        raise FileExistsError(output)
    slots.STAGGER_S = 120.0
    with slot_gate if slot_gate is not None else nullcontext():
        slots.acquire_brain_slot(f"steer pilot {arm}", min_free_gb=min_free_gb)
        available = slots._free_gb()
        if available < min_free_gb:
            raise RuntimeError(f"Starting this trial requires {min_free_gb} GiB available")
    print(f"Brain slot acquired. Available physical/commit headroom: {available:.2f} GiB.", flush=True)
    table = malecns.annotations(dataset)
    receptor_type = table.cell_type.fillna("")
    sides = ("left", "right")
    orn_ids = {side: table.index[receptor_type.str.startswith("ORN_") & table.side.eq(side)]
               for side in sides}
    dm1_ids = {side: table.index[receptor_type.eq("ORN_DM1") & table.side.eq(side)]
               for side in sides}
    extra_ids = set(orn_ids["left"]) | set(orn_ids["right"])
    leg_monitor = None
    legs_on = config.get("leg_mechanosensation", False)
    if log_leg_spikes:
        from fly_reembodiment.leg_feedback import LegSpikeMonitor
        from fly_reembodiment.leg_senses import CLASSES

        leg_monitor = LegSpikeMonitor(table)
        if not legs_on:
            extra_ids.update(leg_monitor.readout_ids)
    if not all(len(dm1_ids[side]) for side in sides):
        raise ValueError("Missing bilateral DM1 annotations")

    native_brain = foraging.make_brain
    native_plume = foraging.make_plume
    native_recorder = foraging.RunRecorder
    plume = None
    added_ids = set()
    leg_samples = None
    leg_drive = None

    def record_samples(sense, ctx):
        nonlocal leg_samples
        rates = native_leg_stimulus(sense, ctx)
        leg_samples = {leg: asdict(sample) for leg, sample in sense.samples.items()}
        return rates

    def make_brain(settings, path, extra_readouts=()):
        brain, circuit = native_brain(settings, path, [*extra_readouts, *sorted(extra_ids)])
        missing = extra_ids.difference(brain.readout_ids)
        if missing:
            raise ValueError(f"Missing {len(missing)} registered spike readouts")
        added_ids.update(extra_ids.difference(circuit["readout_ids"], extra_readouts))
        if leg_monitor is not None:
            step = brain.step

            def record_drive(dt, stimulus):
                nonlocal leg_drive
                leg_drive = {
                    name: [sum(stimulus.get(cell, 0.0) for cell in cells)
                           for cells in leg_monitor.groups[name]]
                    for name in CLASSES
                }
                return step(dt, stimulus)

            brain.step = record_drive
        return brain, circuit

    def make_plume(settings, food, wind, index):
        nonlocal plume
        plume = plume_for(settings, food, index, native_plume)
        return plume

    class Recorder(native_recorder):
        def append(self, row):
            counts = row["spike_counts"]
            logged = row | {
                "orn_spikes": [sum(counts[cell] for cell in orn_ids[side]) for side in sides],
                "dm1_spikes": [sum(counts[cell] for cell in dm1_ids[side]) for side in sides],
                "plume_wind_from_rad": plume.wind_from_rad,
                "puffs": plume.puffs.tolist(),
            }
            if leg_monitor is not None:
                logged["leg_spikes"] = leg_monitor.counts(counts)
                logged["leg_input"] = {"samples": leg_samples, "drive_hz": leg_drive}
            for field in ("spike_counts", "rates_hz"):
                logged[field] = {
                    cell: value for cell, value in row[field].items() if cell not in added_ids
                }
                row[field] = logged[field]
            super().append(logged)

    with ExitStack() as patches:
        patches.enter_context(patch.object(foraging, "make_brain", make_brain))
        patches.enter_context(patch.object(foraging, "make_plume", make_plume))
        patches.enter_context(patch.object(foraging, "RunRecorder", Recorder))
        if log_leg_spikes and legs_on:
            native_leg_stimulus = foraging.LegMechanosensation.stimulus
            patches.enter_context(patch.object(foraging.LegMechanosensation, "stimulus", record_samples))
        if arm == "no-yaw":
            patches.enter_context(patch.object(MeasuredSteeringReadout, "read", disconnected))
        metrics = foraging.run_food_seeking(config, output, dataset)
    print(json.dumps(metrics), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_subparsers(dest="action", required=True)
    action.add_parser("list", help="list all registered arm, seed and bearing tuples")
    run = action.add_parser("run", help="run one registered brain trial")
    run.add_argument("arm", choices=ARMS)
    run.add_argument("seed", type=int, choices=SEEDS)
    run.add_argument("bearing", choices=BEARINGS)
    run.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.action == "list":
        for arm, seed, bearing in trials():
            print(arm, seed, bearing)
        return
    run_trial(args.arm, args.seed, args.bearing, args.output.resolve())


if __name__ == "__main__":
    main()
