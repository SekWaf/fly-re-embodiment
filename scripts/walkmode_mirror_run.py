#!/usr/bin/env python3
"""Held-still mirrored-right-antenna test (docs/tracks/walkmode-mirror-PLAN.md). [PROPOSED] option
malecns_mirror_antenna_wind (D-FLY-6 unanswered; exploratory). Based on walkmode_groups_run.py. Walking mode on (177 Hz x
2 mV on both DNa02), smell 0.044, gain 15 Hz per JO cell (per active cell 15/sqrt(2)), 4 s. Seeds 157-162 (worker 1) /
163-168 (worker 2). 8 arms per seed; groups driven directly (no bearing); BOTH antennae scaled C x 22/46, E x 110/157
(right = mirrored copies, 46 C + 157 E), giving the same summed inputs as walkmode-groups (E 1167 Hz, C 233 Hz)."""
import argparse
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path.cwd() / "scripts"))
import walkmode_run as WM  # noqa: E402
import wind_still_run as W  # noqa: E402

DRIVE_HZ, ODOR, GAIN = 177.0, 0.044, 15.0
SHARDS = {1: (157, 158, 159, 160, 161, 162), 2: (163, 164, 165, 166, 167, 168)}
SCALE = {"C_left": 22 / 46, "E_left": 110 / 157, "C_right": 22 / 46, "E_right": 110 / 157}  # same totals as walkmode-groups (avoids the floor)
JO_MIRROR_SIZES = {"C_left": 46, "C_right": 46, "E_left": 157, "E_right": 157}
ARMS = {"off": (), "E_left": ("E_left",), "E_right": ("E_right",), "C_left": ("C_left",), "C_right": ("C_right",),
        "matched_left": ("C_left", "E_right"), "matched_right": ("C_right", "E_left"),
        "matched_front": ("E_left", "E_right")}


def group_rates(wind, groups):
    left = dict(W.wind_rates(wind, GAIN, "left")[0])    # C_left + E_right, verified routing; copy (encoder reuses its dict)
    right = dict(W.wind_rates(wind, GAIN, "right")[0])  # C_right + E_left
    full = {c: max(left.get(c, 0.0), right.get(c, 0.0)) for c in left.keys() | right.keys()}  # each call lists inactive cells at 0
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    return {c: full[c] * SCALE[g] for g in groups for c in jo[g]}


def build_mirror():
    """WM.build with the mirrored right antenna; same setup checks, JO sizes 46/46 and 157/157."""
    from still_fly_smell_sides import build_assay

    config = json.loads(W.MANIFEST.read_bytes())["config"]
    if (config["coupling_s"] != WM.DT or config["hunger_hours"] != 24 or config["taste_hunger_hours"] != 24
            or config["connectome"] != "malecns-v1.0" or config["wind_sense_hz"] != 0
            or config.get("native_measured_wind_axis") or config.get("native_head_frame_wind")
            or config.get("malecns_mirror_antenna_wind")):
        raise ValueError("manifest does not match the preregistered setup")
    config.update({"wind_sense_hz": WM.WIND_HZ, "dn_drive_hz": 1.0, "dn_drive_mv": 2.0, "dn_drive_types": ["DNa02"],
                   "malecns_mirror_antenna_wind": True})
    brain, parts, smell = build_assay(config, Path(config["dataset_path"]))
    wind, = (s for s in parts.senses if s.name == "wind")
    walk, = (s for s in parts.senses if s.name == "walking_state_drive")
    sizes = {f"{z}_{sd}": len(v) for (z, sd), v in wind.encoder.ids.items()}
    if wind.encoder.axis_deg != 45 or sizes != JO_MIRROR_SIZES:
        raise ValueError(f"unexpected wind axis or JO sizes {sizes}")
    known = set(map(str, brain.neuron_ids))
    missing = [c for v in wind.encoder.ids.values() for c in v if str(c) not in known]
    if missing:
        raise ValueError(f"{len(missing)} wind ids not in the brain")
    from fly_reembodiment.brain.malecns import MIRROR_ID_OFFSET
    if any(sorted(map(str, wind.encoder.ids[(z, "right")])) != sorted(str(MIRROR_ID_OFFSET + int(c)) for c in wind.encoder.ids[(z, "left")]) for z in ("C", "E")):
        raise ValueError("right wind ids are not the mirrored copies of the left")
    prov = brain.metadata["provenance"].get("mirror_antenna_wind")
    if not prov or prov["copies"] != 203:
        raise ValueError(f"mirror report missing or wrong: {prov}")
    print("mirror report:", json.dumps(prov), flush=True)
    from fly_reembodiment.motor import MeasuredSteeringReadout
    st = parts.steering
    if not isinstance(st, MeasuredSteeringReadout) or any((st.lean, st.p9_turn_gain, st.dng13_gain)):
        raise ValueError("expected measured DNa01/DNa02 decoding without extra terms")
    walk.attach(brain, None)
    return config, brain, parts, smell, wind, walk


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", type=int, choices=(1, 2), required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--smoke", action="store_true")
    a = p.parse_args()
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    import numpy as np
    from arena_replay import set_priority
    from fly_reembodiment.slots import acquire_brain_slot

    set_priority()
    acquire_brain_slot("walkmode-mirror")
    print("brain slot ready", flush=True)
    config, brain, parts, smell, wind, walk = build_mirror()
    steering = parts.steering
    index = {c: i for i, c in enumerate(brain.neuron_ids)}
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    groups = {f"{n}_{s}": [index[c] for c in steering.ids[n][s]] for n in ("DNa01", "DNa02") for s in W.SIDES}
    groups |= {k: [index[c] for c in v] for k, v in jo.items()}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    rates = {arm: group_rates(wind, g) for arm, g in ARMS.items()}
    if a.smoke:
        WM.STEPS = 10
    a.output.mkdir(parents=True, exist_ok=False)
    names = list(ARMS)[:2] if a.smoke else list(ARMS)
    seeds = SHARDS[a.worker][:1] if a.smoke else SHARDS[a.worker]
    rows, all_counts = [], []
    for seed in seeds:
        for arm in names:
            c, yaw, sp = WM.trial(brain, smell, steering, state, dynamics, seed, ODOR, rates[arm], walk.ids, DRIVE_HZ, groups)
            rows.append({"seed": seed, "arm": arm, "yaw_deg_s": yaw, "spikes": sp})
            all_counts.append(c.astype(np.int32))
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "spikes"}), flush=True)
    ref = names.index("matched_right") if not a.smoke else 1
    rep = WM.trial(brain, smell, steering, state, dynamics, seeds[0], ODOR, rates[names[ref]], walk.ids, DRIVE_HZ, groups)
    identical = bool(np.array_equal(rep[0], all_counts[ref]) and rep[1] == rows[ref]["yaw_deg_s"])
    print("replicate identical:", identical, flush=True)
    np.savez_compressed(a.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (a.output / "trials.json").write_text(json.dumps({
        "drive_hz": DRIVE_HZ, "odor": ODOR, "gain": GAIN, "steps": WM.STEPS, "dt_s": WM.DT, "replicate_identical": identical,
        "scale": SCALE, "mirror_antenna_wind": brain.metadata["provenance"]["mirror_antenna_wind"], "manifest_sha256": hashlib.sha256(W.MANIFEST.read_bytes()).hexdigest(),
        "weights_sha256": state["weights_sha256"],
        "input_hz_sum": {arm: {k: float(sum(rates[arm].get(c, 0) for c in v)) for k, v in jo.items()} for arm in ARMS},
        "rows": rows}, indent=1))
    return int(not identical)


if __name__ == "__main__":
    raise SystemExit(main())
