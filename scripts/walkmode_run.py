#!/usr/bin/env python3
"""Held-still "walking mode" x wind test (docs/tracks/walkmode-wind-PLAN.md).

Walking mode (D-FLY-5 item 1, [PROPOSED], off by default in the model): a Poisson background onto both DNa02 cells,
2 mV per event, at a rate calibrated so DNa02 fires at the measured walking rate (~20 Hz, Rayshubskiy recordings,
docs/tracks/dna02-measured-rates.md). One brain object per worker; the "off" arms give the same cells rate 0.
Modes:
  calibrate --rates R1 R2 ...   air only (no smell, no wind), seeds 300-303, 4 s; prints DNa02 Hz per side.
  run --drive-hz X --worker N   seeds 129-132 (worker 1) or 133-136 (worker 2): drive off/on x smell 0/0.044 x
                                wind off/left/right at 15 Hz per JO cell, 4 s; saves rows + all-cell counts.
"""
import argparse
import copy
import hashlib
import json
import math
import os
import sys
from pathlib import Path

sys.path.append(str(Path.cwd() / "scripts"))
import wind_still_run as W  # noqa: E402

DT, STEPS = 0.02, 200  # 4 s
WIND_HZ = 15.0
CAL_SEEDS = (300, 301, 302, 303)
SHARDS = {1: (129, 130, 131, 132), 2: (133, 134, 135, 136)}
ODORS = (0.0, 0.044)
WINDS = ("off", "left", "right")
DRIVES = ("off", "on")


def build():
    from still_fly_smell_sides import build_assay

    config = json.loads(W.MANIFEST.read_bytes())["config"]
    # Same setup checks as wind_still_run.run (reviewed plan).
    if (config["coupling_s"] != DT or config["hunger_hours"] != 24 or config["taste_hunger_hours"] != 24
            or config["connectome"] != "malecns-v1.0" or config["wind_sense_hz"] != 0
            or config.get("native_measured_wind_axis") or config.get("native_head_frame_wind")):
        raise ValueError("manifest does not match the preregistered setup")
    # dn_drive_hz 1.0 only makes make_parts build the drive part; the real rate is passed per trial.
    config.update({"wind_sense_hz": WIND_HZ, "dn_drive_hz": 1.0, "dn_drive_mv": 2.0, "dn_drive_types": ["DNa02"]})
    brain, parts, smell = build_assay(config, Path(config["dataset_path"]))
    wind, = (s for s in parts.senses if s.name == "wind")
    walk, = (s for s in parts.senses if s.name == "walking_state_drive")
    if wind.encoder.axis_deg != 45 or {f"{z}_{sd}": len(v) for (z, sd), v in wind.encoder.ids.items()} != W.JO_SIZES:
        raise ValueError("unexpected wind axis or JO cell counts")
    from fly_reembodiment.motor import MeasuredSteeringReadout
    st = parts.steering
    if not isinstance(st, MeasuredSteeringReadout) or any((st.lean, st.p9_turn_gain, st.dng13_gain)):
        raise ValueError("expected measured DNa01/DNa02 decoding without extra terms")
    walk.attach(brain, None)
    dna02 = {s: parts.steering.ids["DNa02"][s] for s in W.SIDES}
    if sorted(walk.ids) != sorted(dna02["left"] + dna02["right"]):
        raise ValueError("walking drive must target exactly the two DNa02 cells")
    return config, brain, parts, smell, wind, walk


def trial(brain, smell, steering, state, dynamics, seed, odor, wind_rates, walk_ids, drive_hz, groups):
    import numpy as np
    from fly_reembodiment.pipeline import ReadoutContext, StepContext, merge_stimuli
    from still_fly_smell_sides import reset_trial

    reset_trial(brain, state, smell, dynamics, seed)
    steering.reset()
    counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
    yaw = []
    walk_rates = dict.fromkeys(walk_ids, drive_hz) if drive_hz > 0 else {}
    for k in range(STEPS):
        t = k * DT
        odor_rates = smell.stimulus(StepContext(t, DT, W.OBS, None, None, (odor, odor)))
        stim = merge_stimuli([("smell", odor_rates), ("wind", wind_rates), ("walking", walk_rates)],
                             exclusive=("smell",))
        rates = brain.step(DT, stim)
        counts += brain.last_all_counts
        steering.read(rates, ReadoutContext(t, DT, False, brain.last_spike_counts))
        yaw.append(steering.filtered)
    if not all(map(math.isfinite, yaw)):
        raise ValueError("nonfinite yaw")
    spikes = {k: int(counts[v].sum()) for k, v in groups.items()}
    return counts, float(np.mean(yaw)), spikes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("calibrate", "run"))
    p.add_argument("--rates", type=float, nargs="*", default=[])
    p.add_argument("--cal-seeds", type=int, nargs="*", default=list(CAL_SEEDS))
    p.add_argument("--drive-hz", type=float)
    p.add_argument("--worker", type=int, choices=(1, 2))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    import numpy as np
    from arena_replay import set_priority
    from fly_reembodiment.slots import acquire_brain_slot

    set_priority()
    acquire_brain_slot("walkmode " + a.mode)
    print("brain slot ready", flush=True)
    config, brain, parts, smell, wind, walk = build()
    steering = parts.steering
    index = {c: i for i, c in enumerate(brain.neuron_ids)}
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    groups = {f"{n}_{s}": [index[c] for c in steering.ids[n][s]] for n in ("DNa01", "DNa02") for s in W.SIDES}
    groups |= {k: [index[c] for c in v] for k, v in jo.items()}
    orn = {s: [c for g in smell.groups[s] for c in g] for s in W.SIDES}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    drives = {arm: W.wind_rates(wind, WIND_HZ, arm)[0] for arm in WINDS}
    a.output.mkdir(parents=True, exist_ok=False)
    if a.mode == "calibrate":
        out = []
        for r in a.rates:
            for seed in a.cal_seeds:
                _, yaw, sp = trial(brain, smell, steering, state, dynamics, seed, 0.0, {}, walk.ids, r, groups)
                row = {"drive_hz": r, "seed": seed, "yaw_deg_s": yaw,
                       "DNa02_left_hz": sp["DNa02_left"] / (STEPS * DT), "DNa02_right_hz": sp["DNa02_right"] / (STEPS * DT),
                       "DNa01_left_hz": sp["DNa01_left"] / (STEPS * DT), "DNa01_right_hz": sp["DNa01_right"] / (STEPS * DT)}
                out.append(row); print(json.dumps(row), flush=True)
        (a.output / "calibration.json").write_text(json.dumps(out, indent=1))
        return 0
    rows, all_counts = [], []
    for seed in SHARDS[a.worker]:
        for drive in DRIVES:
            for odor in ODORS:
                for arm in WINDS:
                    hz = a.drive_hz if drive == "on" else 0.0
                    c, yaw, sp = trial(brain, smell, steering, state, dynamics, seed, odor, drives[arm], walk.ids, hz, groups)
                    rows.append({"seed": seed, "drive": drive, "odor": odor, "wind": arm, "yaw_deg_s": yaw, "spikes": sp})
                    all_counts.append(c.astype(np.int32))
                    print(json.dumps({k: v for k, v in rows[-1].items() if k != "spikes"}), flush=True)
    rep = trial(brain, smell, steering, state, dynamics, SHARDS[a.worker][0], ODORS[1], drives["left"], walk.ids,
                a.drive_hz, groups)
    first = next(i for i, r in enumerate(rows) if r["drive"] == "on" and r["odor"] == ODORS[1] and r["wind"] == "left")
    identical = bool(np.array_equal(rep[0], all_counts[first]) and rep[1] == rows[first]["yaw_deg_s"])
    print("replicate identical:", identical, flush=True)
    np.savez_compressed(a.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (a.output / "trials.json").write_text(json.dumps({
        "drive_hz": a.drive_hz, "wind_hz": WIND_HZ, "steps": STEPS, "dt_s": DT, "replicate_identical": identical,
        "manifest_sha256": hashlib.sha256(W.MANIFEST.read_bytes()).hexdigest(),
        "weights_sha256": state["weights_sha256"], "jo_sizes": {k: len(v) for k, v in jo.items()},
        "orn_sizes": {k: len(v) for k, v in orn.items()}, "rows": rows}, indent=1))
    return int(not identical)


if __name__ == "__main__":
    raise SystemExit(main())
