#!/usr/bin/env python3
"""Observation, not a test: held-still wind left vs right at 40 Hz (the strongest sweep gain), saving every cell's
spike count, to find where the wind-side signal fades on the way to the turn cells. Same setup and seeds as
docs/tracks/wind-still-PLAN.md (runner functions reused unchanged); only all-cell counts are added.
"""
import argparse
import copy
import json
import os
import sys
from pathlib import Path

sys.path.append(str(Path.cwd() / "scripts"))
import wind_still_run as W  # noqa: E402

ARMS = ("off", "left", "right")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", type=int, choices=(1, 2), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    import numpy as np

    from arena_replay import set_priority
    from fly_reembodiment.slots import acquire_brain_slot
    from still_fly_smell_sides import build_assay

    set_priority()
    config = json.loads(W.MANIFEST.read_bytes())["config"]
    config["wind_sense_hz"] = 40.0
    acquire_brain_slot("wind trace")
    print("brain slot ready", flush=True)
    brain, parts, smell = build_assay(config, Path(config["dataset_path"]))
    wind, = (s for s in parts.senses if s.name == "wind")
    orn_ids = {side: [c for g in smell.groups[side] for c in g] for side in W.SIDES}
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    drives = {arm: W.wind_rates(wind, 40.0, arm) for arm in ARMS}
    rows, counts = [], []
    for seed in W.SHARDS[args.worker]:
        for odor in W.ODORS:
            for arm in ARMS:
                c, yaw, _ = W.run_trial(brain, smell, parts.steering, state, dynamics, seed, odor,
                                        drives[arm][0], orn_ids)
                rows.append({"seed": seed, "odor": odor, "arm": arm, "yaw_deg_s": float(np.mean(yaw))})
                counts.append(c.astype(np.int32))
                print(json.dumps(rows[-1]), flush=True)
    args.output.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(args.output / "all_counts.npz", counts=np.asarray(counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str))
    (args.output / "trials.json").write_text(json.dumps({"rows": rows}, indent=1))


if __name__ == "__main__":
    main()
