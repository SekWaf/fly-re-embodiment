"""Run the registered FlyWire constant-input or frozen replay assay."""

import argparse
import copy
import hashlib
import json
import math
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "scripts"))

import arena_replay as replay

RUN = ROOT / "runs/flywire-sides"
MANIFEST = RUN / "manifest.json"
CLIPS = ROOT / "runs/arena-replay/clips.json"
CLIPS_SHA256 = "c04adb677670c4a26c2793945feb7e4acce840db3ebb8493759713a619adb223"
LEVELS = (0.044, 0.17)
SEEDS = tuple(range(145, 161))
CONSTANT_ARMS = ("none", "left", "right", "both")
RELAYS = ("DM1_lPN", "VA2_adPN")


def frozen_clips(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CLIPS_SHA256:
        raise ValueError("frozen clips differ from the registered arena replay")
    return json.loads(raw)["clips"]


def wait_for_slot(smoke):
    from fly_reembodiment.slots import acquire_brain_slot

    def skip():
        print("smoke skipped: shared slot unavailable after 15 minutes", flush=True)
        os._exit(124)

    os.environ.setdefault("FLY_BRAIN_SLOTS", "1")
    os.environ.setdefault("FLY_BRAIN_MAX_CONCURRENT", "2")
    if smoke:
        timer = threading.Timer(900, skip)
        timer.daemon = True
        timer.start()
        try:
            acquire_brain_slot("FlyWire sides smoke")
        finally:
            timer.cancel()
    else:
        acquire_brain_slot("FlyWire sides")
    print("brain slot ready", flush=True)


def count_groups(brain, steering, dataset, include_relays):
    import numpy as np
    from fly_reembodiment.brain.antennal_lobe import load_annotations

    table = load_annotations(dataset).reindex(brain.neuron_ids)
    types = table.cell_type.fillna("")
    masks = {"ORN": types.str.startswith("ORN_"),
             "DNa01": types.eq("DNa01"), "DNa02": types.eq("DNa02")}
    if include_relays:
        masks.update({name: types.eq(name) for name in RELAYS})
    groups = {f"{name}_{side}": np.flatnonzero(mask & table.side.eq(side))
              for name, mask in masks.items() for side in replay.SIDES}
    if any(not len(indices) for indices in groups.values()):
        raise ValueError("empty count group")
    for name in ("DNa01", "DNa02"):
        for side in replay.SIDES:
            ids = {brain.neuron_ids[index] for index in groups[f"{name}_{side}"]}
            if ids != set(steering.ids[name][side]) or not ids.issubset(brain.readout_ids):
                raise ValueError(f"count and decoder IDs disagree for {name} {side}")
    return groups


def run(args):
    from still_fly_smell_sides import ARMS, StepContext, build_assay, reset_trial
    from fly_reembodiment.motor import MeasuredSteeringReadout
    from fly_reembodiment.pipeline import ReadoutContext
    import numpy as np

    constant = args.mode == "constant"
    config_bytes = args.manifest.read_bytes()
    config = json.loads(config_bytes)["config"]
    if (config["connectome"] != "flywire-v783" or config["coupling_s"] != replay.DT
            or config["engine"] != "fast" or config["wind_sense_hz"] != 0):
        raise ValueError("expected FlyWire fast brain on the 20 ms grid with wind off")
    dataset = Path(config["dataset_path"]).expanduser()
    if constant:
        steps, pre_steps = (10 if args.smoke else 100), 0
        seeds, arms = ((144,), ("left",)) if args.smoke else (SEEDS, CONSTANT_ARMS)
        jobs = [({"level": args.level, "seed": seed, "arm": arm},
                 [(args.level * ARMS[arm][0], args.level * ARMS[arm][1])] * steps)
                for seed in seeds for arm in arms]
    else:
        steps, pre_steps = replay.CLIP_STEPS, replay.PRE_STEPS
        jobs = [({"clip": clip["clip"], "seed": seed, "arm": arm},
                 list(replay.arm_samples(clip["odor"], arm)))
                for clip in frozen_clips(args.clips) if clip["clip"] in args.clip_ids
                for seed in replay.SEEDS for arm in replay.ARMS]

    replay.set_priority()
    wait_for_slot(args.smoke)
    started = time.monotonic()
    args.output.mkdir(parents=True, exist_ok=False)
    brain, parts, smell = build_assay(config, dataset)
    steering = parts.steering
    if not isinstance(steering, MeasuredSteeringReadout) or any(
        (steering.lean, steering.p9_turn_gain, steering.dng13_gain)
    ):
        raise ValueError("expected measured DNa01+DNa02 steering without extra terms")
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    groups = count_groups(brain, steering, dataset, include_relays=constant)
    print(f"FlyWire neurons: {len(brain.neuron_ids)} | setup: {time.monotonic() - started:.1f}s",
          flush=True)
    print("groups:", {name: len(indices) for name, indices in groups.items()}, flush=True)

    def trial(seed, stimulus):
        reset_trial(brain, state, smell, dynamics, seed)
        steering.reset()
        counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
        yaw = []
        for step, pair in enumerate([(0.0, 0.0)] * pre_steps + stimulus):
            t = step * replay.DT
            context = StepContext(t, replay.DT, None, None, None, pair)
            rates = brain.step(replay.DT, smell.stimulus(context))
            steering.read(rates, ReadoutContext(t, replay.DT, False, brain.last_spike_counts))
            if step >= pre_steps:
                counts += brain.last_all_counts
                yaw.append(steering.filtered)
        if len(yaw) != steps or not all(math.isfinite(value) for value in yaw):
            raise ValueError("wrong number of yaw samples or nonfinite decoded yaw")
        return counts.astype(np.int32), yaw

    rows, all_counts, yaw_series = [], [], []
    for keys, stimulus in jobs:
        counts, yaw = trial(keys["seed"], stimulus)
        row = {**keys, "yaw_deg_s": math.fsum(yaw) / steps}
        row.update({name: int(counts[indices].sum()) for name, indices in groups.items()})
        all_counts.append(counts)
        yaw_series.append(yaw)
        rows.append(row)
        print(json.dumps(row), f"{time.monotonic() - started:.1f}s", flush=True)

    replicate = None
    if args.smoke:
        print("smoke: one trial, 0.20 s, repeat skipped", flush=True)
    else:
        counts, yaw = trial(jobs[0][0]["seed"], jobs[0][1])
        replicate = bool(np.array_equal(counts, all_counts[0]) and yaw == yaw_series[0])
        print("replicate identical:", replicate, flush=True)
    np.savez_compressed(args.output / "all_counts.npz", counts=np.asarray(all_counts),
                        neuron_ids=np.asarray(brain.neuron_ids, dtype=str),
                        yaw_deg_s=np.asarray(yaw_series))
    result = {"manifest_sha256": hashlib.sha256(config_bytes).hexdigest(),
              "weights_sha256": state["weights_sha256"], "smoke": args.smoke,
              "dt_s": replay.DT, "steps": steps, "pre_steps": pre_steps,
              "replicate_identical": replicate,
              "groups": {name: indices.tolist() for name, indices in groups.items()}, "rows": rows}
    if not constant:
        result["clips_sha256"] = CLIPS_SHA256
    (args.output / "trials.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return int(replicate is False)


def main():
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("constant", "replay"))
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--save-all", action="store_true", required=True)
    parser.add_argument("--level", type=float, choices=LEVELS)
    parser.add_argument("--clips", type=Path, default=CLIPS)
    parser.add_argument("--clip-ids", type=int, nargs="+")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.mode == "constant":
        if args.level is None or args.clip_ids or (args.smoke and args.level != LEVELS[0]):
            parser.error("constant input requires one level; the smoke uses level 0.044")
    elif args.smoke or tuple(args.clip_ids or ()) not in (replay.CLIPS[:2], replay.CLIPS[2:]):
        parser.error("replay requires the registered clip pairs and full duration")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
