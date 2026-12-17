#!/usr/bin/env python3
"""Held-still smell-gating test of the wind turn (docs/tracks/walkmode-smellgate-PLAN.md). Same brain, settings, seeds
and wind inputs as walkmode-groups (its off / E_left / matched_left / matched_right arms with smell must reproduce
exactly): walking mode on (177 Hz x 2 mV on both DNa02), gain 15, left antenna scaled C x 22/46, E x 110/157, 4 s,
seeds 145-150 (worker 1) / 151-156 (worker 2). Arms per seed: smell {0.044, 0 (no odour; resting smell-cell firing
stays)} x wind {off, E_left, wind from the left (C_left + E_right), wind from the right (C_right + E_left)} = 8."""
import argparse
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path.cwd() / "scripts"))
import walkmode_groups_run as GR  # noqa: E402
import walkmode_run as WM  # noqa: E402
import wind_still_run as W  # noqa: E402

DRIVE_HZ, GAIN = GR.DRIVE_HZ, GR.GAIN
SHARDS = GR.SHARDS
SMELL = {"smell": 0.044, "nosmell": 0.0}
WINDS = {"off": (), "E_left": ("E_left",), "matched_left": ("C_left", "E_right"), "matched_right": ("C_right", "E_left")}
ARMS = {f"{w}|{s}": (g, SMELL[s]) for s in SMELL for w, g in WINDS.items()}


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
    acquire_brain_slot("walkmode-smellgate")
    print("brain slot ready", flush=True)
    config, brain, parts, smell, wind, walk = WM.build()
    steering = parts.steering
    index = {c: i for i, c in enumerate(brain.neuron_ids)}
    jo = {f"{z}_{s}": ids for (z, s), ids in wind.encoder.ids.items()}
    groups = {f"{n}_{s}": [index[c] for c in steering.ids[n][s]] for n in ("DNa01", "DNa02") for s in W.SIDES}
    groups |= {k: [index[c] for c in v] for k, v in jo.items()}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    rates = {arm: GR.group_rates(wind, g) for arm, (g, _) in ARMS.items()}
    if a.smoke:
        WM.STEPS = 10
    a.output.mkdir(parents=True, exist_ok=False)
    names = ["E_left|smell", "E_left|nosmell"] if a.smoke else list(ARMS)
    seeds = SHARDS[a.worker][:1] if a.smoke else SHARDS[a.worker]
    rows, all_counts = [], []
    for seed in seeds:
        for arm in names:
            c, yaw, sp = WM.trial(brain, smell, steering, state, dynamics, seed, ARMS[arm][1], rates[arm], walk.ids, DRIVE_HZ, groups)
            rows.append({"seed": seed, "arm": arm, "yaw_deg_s": yaw, "spikes": sp})
            all_counts.append(c.astype(np.int32))
            print(json.dumps({k: v for k, v in rows[-1].items() if k != "spikes"}), flush=True)
    ref = names.index("E_left|nosmell")
    rep = WM.trial(brain, smell, steering, state, dynamics, seeds[0], ARMS[names[ref]][1], rates[names[ref]], walk.ids, DRIVE_HZ, groups)
    identical = bool(np.array_equal(rep[0], all_counts[ref]) and rep[1] == rows[ref]["yaw_deg_s"])
    print("replicate identical:", identical, flush=True)
    np.savez_compressed(a.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (a.output / "trials.json").write_text(json.dumps({
        "drive_hz": DRIVE_HZ, "smell": SMELL, "gain": GAIN, "steps": WM.STEPS, "dt_s": WM.DT, "replicate_identical": identical,
        "scale": GR.SCALE, "manifest_sha256": hashlib.sha256(W.MANIFEST.read_bytes()).hexdigest(),
        "weights_sha256": state["weights_sha256"],
        "input_hz_sum": {arm: {k: float(sum(rates[arm].get(c, 0) for c in v)) for k, v in jo.items()} for arm in ARMS},
        "rows": rows}, indent=1))
    return int(not identical)


if __name__ == "__main__":
    raise SystemExit(main())
