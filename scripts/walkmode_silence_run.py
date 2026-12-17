#!/usr/bin/env python3
"""Held-still silencing test of the left-E wind turn (docs/tracks/walkmode-silence-PLAN.md). Same brain, settings and
seeds as walkmode-groups (its off and E_left arms must reproduce exactly). Silencing = the brain's per-cell silenced
flag (no firing, no drive), set after each trial reset. Based on walkmode_groups_run.py: Walking mode on (177 Hz x 2 mV on
both DNa02), smell 0.044, gain 15 Hz per JO cell (owner-approved sweep value; per active cell 15/sqrt(2) as the encoder
gives at the 45 deg axis), 4 s. Seeds 145-150 (worker 1) / 151-156 (worker 2). 8 arms per seed; groups are driven
directly (no bearing), left-antenna groups scaled to the right antenna's cell count (C_left x 22/46, E_left x 110/157)
so mirror pairs get equal summed input."""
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
SHARDS = {1: (145, 146, 147, 148, 149, 150), 2: (151, 152, 153, 154, 155, 156)}
SCALE = {"C_left": 22 / 46, "E_left": 110 / 157, "C_right": 1.0, "E_right": 1.0}
SILENCE = {"none": [], "AMMC003_521009": ["521009"], "DNb06_L": "DNb06:L", "DNp21_L": "DNp21:L", "DNg29_L": "DNg29:L",
           "PS059_L": "PS059:L", "MDN_DNpe023": "MDN+DNpe023:LR"}
ARMS = {f"{w}|{k}": (("E_left",) if w == "E_left" else ()) for k in SILENCE for w in ("off", "E_left")}


def group_rates(wind, groups):
    left = dict(W.wind_rates(wind, GAIN, "left")[0])    # C_left + E_right, verified routing; copy (encoder reuses its dict)
    right = dict(W.wind_rates(wind, GAIN, "right")[0])  # C_right + E_left
    full = {c: max(left.get(c, 0.0), right.get(c, 0.0)) for c in left.keys() | right.keys()}  # each call lists inactive cells at 0
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    return {c: full[c] * SCALE[g] for g in groups for c in jo[g]}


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
    acquire_brain_slot("walkmode-silence")
    print("brain slot ready", flush=True)
    config, brain, parts, smell, wind, walk = WM.build()
    steering = parts.steering
    index = {c: i for i, c in enumerate(brain.neuron_ids)}
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    groups = {f"{n}_{s}": [index[c] for c in steering.ids[n][s]] for n in ("DNa01", "DNa02") for s in W.SIDES}
    groups |= {k: [index[c] for c in v] for k, v in jo.items()}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    rates = {arm: group_rates(wind, g) for arm, g in ARMS.items()}
    from fly_reembodiment.brain import malecns
    t = malecns.annotations(Path(config["dataset_path"])); t.index = t.index.astype(str)
    sd = dict(zip(t.index, malecns._side(t)))
    sil_idx = {}
    for k, v in SILENCE.items():
        if isinstance(v, str):
            types, sides = v.split(":"); types = types.split("+")
            ids_ = [c for c in t.index[t.type.isin(types)] if sd[c] in sides]
        else:
            ids_ = v
        if k != "none" and not ids_:
            raise ValueError(f"no cells for {k}")
        sil_idx[k] = np.array([index[c] for c in ids_], dtype=int)
        print("silence", k, ids_, flush=True)
    if a.smoke:
        WM.STEPS = 10
    a.output.mkdir(parents=True, exist_ok=False)
    names = list(ARMS)[:2] if a.smoke else list(ARMS)
    seeds = SHARDS[a.worker][:1] if a.smoke else SHARDS[a.worker]
    import still_fly_smell_sides as SF
    base_reset = SF.reset_trial
    current = {"idx": np.array([], dtype=int)}

    def reset_with_silence(brain_, state_, smell_, dynamics_, seed_):
        base_reset(brain_, state_, smell_, dynamics_, seed_)
        brain_._silenced[:] = False
        brain_._silenced[current["idx"]] = True

    SF.reset_trial = reset_with_silence
    rows, all_counts = [], []
    for seed in seeds:
        for arm in names:
            current["idx"] = sil_idx[arm.split("|")[1]]
            c, yaw, sp = WM.trial(brain, smell, steering, state, dynamics, seed, ODOR, rates[arm], walk.ids, DRIVE_HZ, groups)
            rows.append({"seed": seed, "arm": arm, "yaw_deg_s": yaw, "spikes": sp})
            all_counts.append(c.astype(np.int32))
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "spikes"}), flush=True)
    ref = names.index("E_left|PS059_L") if not a.smoke else 1
    current["idx"] = sil_idx[names[ref].split("|")[1]]
    rep = WM.trial(brain, smell, steering, state, dynamics, seeds[0], ODOR, rates[names[ref]], walk.ids, DRIVE_HZ, groups)
    identical = bool(np.array_equal(rep[0], all_counts[ref]) and rep[1] == rows[ref]["yaw_deg_s"])
    print("replicate identical:", identical, flush=True)
    np.savez_compressed(a.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (a.output / "trials.json").write_text(json.dumps({
        "drive_hz": DRIVE_HZ, "odor": ODOR, "gain": GAIN, "steps": WM.STEPS, "dt_s": WM.DT, "replicate_identical": identical,
        "scale": SCALE, "silence": {k: [str(brain.neuron_ids[i]) for i in v] for k, v in sil_idx.items()}, "manifest_sha256": hashlib.sha256(W.MANIFEST.read_bytes()).hexdigest(),
        "weights_sha256": state["weights_sha256"],
        "input_hz_sum": {arm: {k: float(sum(rates[arm].get(c, 0) for c in v)) for k, v in jo.items()} for arm in ARMS},
        "rows": rows}, indent=1))
    return int(not identical)


if __name__ == "__main__":
    raise SystemExit(main())
