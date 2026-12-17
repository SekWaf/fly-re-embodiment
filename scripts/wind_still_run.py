#!/usr/bin/env python3
"""Run one seed shard of the preregistered held-still wind × smell assay."""

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace

MANIFEST = Path("runs/hungry-pilot/active-24001/manifest.json")
SEEDS = tuple(range(121, 129))
SHARDS = {1: SEEDS[:4], 2: SEEDS[4:]}
SWEEP = (5.0, 15.0, 40.0)
DT, STEPS = 0.02, 100
ODORS = (0.0, 0.044)
BEARINGS = {"off": None, "left": math.pi / 2, "right": -math.pi / 2, "front": 0.0, "rear": math.pi}
ACTIVE = {
    "off": (),
    "left": ("C_left", "E_right"),
    "right": ("C_right", "E_left"),
    "front": ("E_left", "E_right"),
    "rear": ("C_left", "C_right"),
}
JO_SIZES = {"C_left": 46, "C_right": 22, "E_left": 157, "E_right": 110}
SIDES = ("left", "right")
OBS = SimpleNamespace(yaw_rad=0.0)

# Also allow these scripts to run from the orchestra staging bundle.
sys.path.append(str(Path.cwd() / "scripts"))


def gains_for(args):
    return SWEEP if args.sweep else (args.wind_hz,)


def gain_argument(parser):
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--wind-hz", type=float, metavar="GAIN_HZ", help="owner-approved peak added Hz")
    choice.add_argument("--sweep", action="store_true", help="owner-approved 5/15/40 Hz sweep")


def validate_gains(parser, gains):
    if any(not (math.isfinite(gain) and 0 < gain <= 10000) for gain in gains):
        parser.error("peak Hz must be finite, positive and at most 10000 (FastBrain input limit)")


def wind_rates(wind, gain, arm):
    """Use the walking wind part with a fixed, neutral heading and explicit bearing."""
    from fly_reembodiment.pipeline import StepContext

    wind.encoder.rate_hz = gain
    jo = {f"{zone}_{side}": ids for (zone, side), ids in wind.encoder.ids.items()}
    bearing = BEARINGS[arm]
    rates = {} if bearing is None else wind.stimulus(StepContext(0, DT, OBS, None, None,
                                                                 wind_from_rad=bearing))
    group_hz = {group: (gain / math.sqrt(2) if group in ACTIVE[arm] else 0.0) for group in jo}
    known = {cell for ids in jo.values() for cell in ids}
    if len(known) != sum(map(len, jo.values())) or rates.keys() - known:
        raise ValueError("JO wind groups overlap or wind addresses unknown cells")
    for group, ids in jo.items():
        if any(not math.isclose(rates.get(cell, 0), group_hz[group], rel_tol=1e-12)
               for cell in ids):
            raise ValueError(f"unexpected wind routing in {arm}: {group}")
    # Persist the actual rate supplied to the first cell, after verifying every group member.
    return rates, {group: rates.get(ids[0], 0.0) for group, ids in jo.items()}


def run_trial(brain, smell, steering, start_state, dynamics, seed, odor, rates, orn_ids):
    import numpy as np

    from fly_reembodiment.pipeline import ReadoutContext, StepContext, merge_stimuli
    from still_fly_smell_sides import reset_trial

    reset_trial(brain, start_state, smell, dynamics, seed)
    steering.reset()
    counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
    yaw = []
    orn_dose = dict.fromkeys(SIDES, 0.0)
    for k in range(STEPS):
        t = k * DT
        odor_rates = smell.stimulus(StepContext(t, DT, OBS, None, None, (odor, odor)))
        stimulus = merge_stimuli([("smell", odor_rates), ("wind", rates)], exclusive=("smell",))
        for side, ids in orn_ids.items():
            orn_dose[side] += DT * sum(odor_rates.get(cell, 0.0) for cell in ids)
        readout_rates = brain.step(DT, stimulus)
        counts += brain.last_all_counts
        steering.read(readout_rates, ReadoutContext(t, DT, False, brain.last_spike_counts))
        yaw.append(steering.filtered)
    if not all(map(math.isfinite, yaw)):
        raise ValueError("nonfinite decoded yaw")
    return counts, yaw, orn_dose


def run(args, gains):
    if os.environ.get("FLY_BRAIN_SLOTS") == "0":
        raise RuntimeError("the full assay requires shared brain slots")
    os.environ["FLY_BRAIN_MAX_CONCURRENT"] = "2"
    from arena_replay import set_priority

    set_priority()
    import numpy as np

    from fly_reembodiment.motor import MeasuredSteeringReadout
    from fly_reembodiment.slots import acquire_brain_slot
    from still_fly_smell_sides import build_assay

    manifest_bytes = MANIFEST.read_bytes()
    config = json.loads(manifest_bytes)["config"]
    if (config["coupling_s"] != DT or config["hunger_hours"] != 24 or
        config["taste_hunger_hours"] != 24 or config["connectome"] != "malecns-v1.0" or
        config["wind_sense_hz"] != 0 or config.get("native_measured_wind_axis") or
        config.get("native_head_frame_wind")):
        raise ValueError("manifest does not match the preregistered setup")
    config["wind_sense_hz"] = gains[0]  # Build the wind part for this assay only.
    acquire_brain_slot("wind still assay")
    print("brain slot ready", flush=True)
    brain, parts, smell = build_assay(config, Path(config["dataset_path"]))
    wind, = (sense for sense in parts.senses if sense.name == "wind")
    jo_ids = {f"{zone}_{side}": ids for (zone, side), ids in wind.encoder.ids.items()}
    if wind.encoder.axis_deg != 45 or {key: len(ids) for key, ids in jo_ids.items()} != JO_SIZES:
        raise ValueError("unexpected wind axis or annotated JO cell counts")
    steering = parts.steering
    if not isinstance(steering, MeasuredSteeringReadout) or any(
        (steering.lean, steering.p9_turn_gain, steering.dng13_gain)
    ):
        raise ValueError("expected measured DNa01/DNa02 decoding without extra terms")
    orn_ids = {side: [cell for group in smell.groups[side] for cell in group] for side in SIDES}
    dn_ids = {f"{name}_{side}": steering.ids[name][side]
              for name in ("DNa01", "DNa02") for side in SIDES}
    if not all(orn_ids.values()) or any(
        not ids or not set(ids).issubset(brain.readout_ids) for ids in dn_ids.values()
    ):
        raise ValueError("missing ORN delivery or steering readout groups")
    index = {cell: i for i, cell in enumerate(brain.neuron_ids)}
    groups = {key: [index[cell] for cell in ids] for key, ids in (jo_ids | orn_ids | dn_ids).items()}
    state = brain.get_state()
    dynamics = copy.deepcopy(smell.dynamics)
    seeds = SHARDS[args.worker]
    rows, repeats = [], []
    for gain in gains:
        drives = {arm: wind_rates(wind, gain, arm) for arm in BEARINGS}
        repeat_key = (seeds[0], ODORS[1], "left")
        for seed in seeds:
            for odor in ODORS:
                for arm, (rates, group_hz) in drives.items():
                    counts, yaw, dose = run_trial(brain, smell, steering, state, dynamics,
                                                  seed, odor, rates, orn_ids)
                    if (seed, odor, arm) == repeat_key:
                        reference = counts, yaw, dose
                    row = {
                        "gain_hz": gain, "seed": seed, "odor": odor, "wind": arm,
                        "jo_hz": group_hz,
                        "jo_cells": {key: counts[groups[key]].tolist() for key in jo_ids},
                        "orn_dose": dose,
                        "spikes": {key: int(counts[indices].sum()) for key, indices in groups.items()},
                        "yaw_deg_s": math.fsum(yaw) / STEPS,
                    }
                    rows.append(row)
                    print(f"{gain:g} Hz seed {seed} odour {odor:g} wind {arm} complete", flush=True)
        repeat = run_trial(brain, smell, steering, state, dynamics, *repeat_key[:2], drives["left"][0],
                           orn_ids)
        identical = bool(np.array_equal(repeat[0], reference[0]) and repeat[1:] == reference[1:])
        repeats.append({"gain_hz": gain, "identical": identical})
        print(f"replicate identical: {identical} ({gain:g} Hz)", flush=True)
    result = {
        "worker": args.worker, "gains_hz": gains, "steps": STEPS, "dt_s": DT, "speed_m_s": 0.04,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "weights_sha256": state["weights_sha256"], "repeats": repeats,
        "jo_ids": jo_ids, "orn_sizes": {side: len(ids) for side, ids in orn_ids.items()},
        "dn_ids": dn_ids, "rows": rows,
    }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
    return int(not all(row["identical"] for row in repeats))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    gain_argument(parser)
    parser.add_argument("--worker", type=int, choices=SHARDS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--validate", action="store_true", help="check the gain argument without running")
    args = parser.parse_args()
    gains = gains_for(args)
    validate_gains(parser, gains)
    if args.validate:
        return 0
    if args.worker is None or args.output is None:
        parser.error("--worker and --output are required for the assay")
    return run(args, gains)


if __name__ == "__main__":
    raise SystemExit(main())
