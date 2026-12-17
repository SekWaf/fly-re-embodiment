#!/usr/bin/env python3
"""Held-still walking mode x wind gain x direction, plus a count-matched arm (docs/tracks/walkmode-gain-PLAN.md).

Walking mode on (DNa02 background 177 Hz x 2 mV, as calibrated in walkmode-wind-PLAN), smell 0.044 both antennae,
4 s, seeds 137-140 (worker 1) / 141-144 (worker 2). Arms per seed (12):
  off; gain 5/15/40 Hz per JO cell x wind from left/right/front; count-matched 15 Hz x left/right
  (left-antenna JO cells scaled so each antenna's summed input equals the right antenna's: C_left x 22/46,
  E_left x 110/157; exploratory diagnostic only, not a model setting).
"""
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

DRIVE_HZ = 177.0
ODOR = 0.044
SHARDS = {1: (137, 138, 139, 140), 2: (141, 142, 143, 144)}
MATCH = {"C_left": 22 / 46, "E_left": 110 / 157}
ARMS = [("off", 0.0, False)] + [(d, g, False) for g in (5.0, 15.0, 40.0) for d in ("left", "right", "front")] + [
    ("left", 15.0, True), ("right", 15.0, True)]


def rates_for(wind, direction, gain, matched):
    if direction == "off":
        return {}
    rates, _ = W.wind_rates(wind, gain, direction)
    if matched:
        jo = {f"{z}_{s}": set(ids) for (z, s), ids in wind.encoder.ids.items()}
        rates = {c: r * next((f for g, f in MATCH.items() if c in jo[g]), 1.0) for c, r in rates.items()}
    return rates


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", type=int, choices=(1, 2), required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--smoke", action="store_true", help="first arm of one seed, 0.2 s; engineering only")
    a = p.parse_args()
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    import numpy as np
    from arena_replay import set_priority
    from fly_reembodiment.slots import acquire_brain_slot

    set_priority()
    acquire_brain_slot("walkmode-gain")
    print("brain slot ready", flush=True)
    config, brain, parts, smell, wind, walk = WM.build()
    steering = parts.steering
    index = {c: i for i, c in enumerate(brain.neuron_ids)}
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    groups = {f"{n}_{s}": [index[c] for c in steering.ids[n][s]] for n in ("DNa01", "DNa02") for s in W.SIDES}
    groups |= {k: [index[c] for c in v] for k, v in jo.items()}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    arm_rates = {arm: rates_for(wind, *arm) for arm in ARMS}
    if a.smoke:
        WM.STEPS = 10
    a.output.mkdir(parents=True, exist_ok=False)
    rows, all_counts = [], []
    seeds = SHARDS[a.worker][:1] if a.smoke else SHARDS[a.worker]
    for seed in seeds:
        for arm in (ARMS[:2] if a.smoke else ARMS):
            c, yaw, sp = WM.trial(brain, smell, steering, state, dynamics, seed, ODOR, arm_rates[arm], walk.ids,
                                  DRIVE_HZ, groups)
            rows.append({"seed": seed, "wind": arm[0], "gain": arm[1], "matched": arm[2], "yaw_deg_s": yaw, "spikes": sp})
            all_counts.append(c.astype(np.int32))
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "spikes"}), flush=True)
    ref = ARMS.index(("right", 15.0, False)) if not a.smoke else 1
    rep = WM.trial(brain, smell, steering, state, dynamics, seeds[0], ODOR, arm_rates[ARMS[ref]], walk.ids, DRIVE_HZ, groups)
    identical = bool(np.array_equal(rep[0], all_counts[ref]) and rep[1] == rows[ref]["yaw_deg_s"])
    print("replicate identical:", identical, flush=True)
    np.savez_compressed(a.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (a.output / "trials.json").write_text(json.dumps({
        "drive_hz": DRIVE_HZ, "odor": ODOR, "steps": WM.STEPS, "dt_s": WM.DT, "replicate_identical": identical,
        "match": MATCH, "manifest_sha256": hashlib.sha256(W.MANIFEST.read_bytes()).hexdigest(),
        "weights_sha256": state["weights_sha256"], "jo_sizes": {k: len(v) for k, v in jo.items()},
        "jo_input_hz_sum": {f"{d}/{g}/{m}": {k: float(sum(arm_rates[(d, g, m)].get(c, 0) for c in v)) for k, v in jo.items()}
                            for (d, g, m) in ARMS},
        "rows": rows}, indent=1))
    return int(not identical)


if __name__ == "__main__":
    raise SystemExit(main())
