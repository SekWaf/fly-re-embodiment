#!/usr/bin/env python3
"""Select frozen stimulus clips and replay them through the still-fly assay."""

import argparse
import copy
import ctypes
import hashlib
import json
import math
import os
import time
from pathlib import Path

DT = 0.02
CLIP_STEPS = 100
PRE_STEPS = 10
CLIPS = (24000, 24001, 24002, 24003)
SEEDS = tuple(range(105, 113))
ARMS = ("native-stronger-left", "stronger-right", "equal", "air")
SIDES = ("left", "right")
MANIFEST = Path("runs/hungry-pilot/active-24001/manifest.json")


def select_clips(root):
    clips = []
    for clip_id in CLIPS:
        source = Path(f"runs/hungry-pilot/active-{clip_id}/trace.jsonl")
        digest = hashlib.sha256()
        samples = []
        with (root / source).open("rb") as trace:
            for index, line in enumerate(trace):
                digest.update(line)
                row = json.loads(line)
                if not math.isclose(row["input_time_s"], index * DT, rel_tol=0, abs_tol=1e-8):
                    raise ValueError(f"{source}: irregular input grid at sample {index}")
                left, right = row["odor"]
                if not all(math.isfinite(value) and value >= 0 for value in (left, right)):
                    raise ValueError(f"{source}: invalid odour at sample {index}")
                samples.append((left, right))
        if len(samples) < CLIP_STEPS:
            raise ValueError(f"{source}: shorter than 2 s")
        means = [(left + right) / 2 for left, right in samples]
        start = max(range(len(samples) - CLIP_STEPS + 1),
                    key=lambda index: math.fsum(means[index:index + CLIP_STEPS]))
        clips.append({"clip": clip_id, "source": source.as_posix(), "sha256": digest.hexdigest(),
                      "start_step": start, "odor": samples[start:start + CLIP_STEPS]})
    return {"dt_s": DT, "clips": clips}


def arm_samples(odor, arm):
    for left, right in odor:
        stronger, weaker = max(left, right), min(left, right)
        mean = (left + right) / 2
        yield {
            ARMS[0]: (stronger, weaker), ARMS[1]: (weaker, stronger),
            "equal": (mean, mean), "air": (0.0, 0.0),
        }[arm]


def set_priority():
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        kernel.GetPriorityClass.argtypes = (ctypes.c_void_p,)
        process = kernel.GetCurrentProcess()
        below_normal = 0x4000
        if not kernel.SetPriorityClass(process, below_normal):
            raise ctypes.WinError(ctypes.get_last_error())
        if kernel.GetPriorityClass(process) != below_normal:
            raise RuntimeError("could not verify BelowNormal process priority")
        print("priority: BelowNormal", flush=True)
    else:
        os.nice(5)


def run(args):
    set_priority()
    import numpy as np

    from fly_reembodiment.motor import MeasuredSteeringReadout
    from fly_reembodiment.pipeline import ReadoutContext
    from fly_reembodiment.slots import acquire_brain_slot
    from lean_audit_run import extended_table
    from still_fly_smell_sides import StepContext, build_assay, reset_trial

    clip_bytes = args.clips.read_bytes()
    frozen = json.loads(clip_bytes)
    if frozen["dt_s"] != DT or tuple(c["clip"] for c in frozen["clips"]) != CLIPS:
        raise ValueError("expected all four frozen clips on the 20 ms grid")
    chosen = [clip for clip in frozen["clips"] if clip["clip"] in args.clip_ids]
    for clip in chosen:
        samples = np.asarray(clip["odor"])
        if samples.shape != (CLIP_STEPS, 2) or not np.isfinite(samples).all() or (samples < 0).any():
            raise ValueError(f"invalid frozen samples for {clip['clip']}")
    manifest_bytes = MANIFEST.read_bytes()
    config = json.loads(manifest_bytes)["config"]
    if config["coupling_s"] != DT:
        raise ValueError("manifest coupling must match the frozen clip grid")
    dataset = Path(config["dataset_path"])
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    if args.smoke:
        os.environ["FLY_BRAIN_MAX_CONCURRENT"] = "1"
        os.environ["FLY_BRAIN_SLOTS"] = "1"
        acquire_brain_slot("arena replay smoke", min_free_gb=18.0)
    else:
        acquire_brain_slot("arena replay")
    print("brain slot ready", flush=True)
    brain, parts, smell = build_assay(config, dataset)
    steering = parts.steering
    if not isinstance(steering, MeasuredSteeringReadout) or any(
        (steering.lean, steering.p9_turn_gain, steering.dng13_gain)
    ):
        raise ValueError("expected DNa01+DNa02 measured steering without extra terms")
    state, dynamics = brain.get_state(), copy.deepcopy(smell.dynamics)
    mirror = brain.metadata["provenance"].get("mirror_missing", {}).get("added", [])
    print(f"neurons: {len(brain.neuron_ids)} | setup: {time.monotonic() - started:.1f}s"
          f" | mirror_missing: {mirror}", flush=True)

    table = extended_table(brain, dataset)
    masks = {"ORN": table.cell_type.fillna("").str.startswith("ORN_"),
             "DNa01": table.type.eq("DNa01"), "DNa02": table.type.eq("DNa02")}
    groups = {f"{name}_{side}": np.flatnonzero(mask & table.side.eq(side))
              for name, mask in masks.items() for side in SIDES}
    if any(len(indices) == 0 for indices in groups.values()):
        raise ValueError("an ORN or turn-cell counts group is empty")
    for name in ("DNa01", "DNa02"):
        for side in SIDES:
            ids = {brain.neuron_ids[index] for index in groups[f"{name}_{side}"]}
            if ids != set(steering.ids[name][side]) or not ids.issubset(brain.readout_ids):
                raise ValueError(f"count and decoder IDs disagree for {name} {side}")

    steps, pre_steps = (10, 0) if args.smoke else (CLIP_STEPS, PRE_STEPS)
    seeds, arms = ((104,), (ARMS[0],)) if args.smoke else (SEEDS, ARMS)

    def trial(clip, seed, arm):
        reset_trial(brain, state, smell, dynamics, seed)
        steering.reset()
        counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
        yaw = []
        odor = [(0.0, 0.0)] * pre_steps + list(arm_samples(clip["odor"][:steps], arm))
        for step, pair in enumerate(odor):
            t = step * DT
            stimulus = smell.stimulus(StepContext(t, DT, None, None, None, pair))
            rates = brain.step(DT, stimulus)
            steering.read(rates, ReadoutContext(t, DT, False, brain.last_spike_counts))
            if step >= pre_steps:
                counts += brain.last_all_counts
                yaw.append(steering.filtered)
        if not all(math.isfinite(value) for value in yaw):
            raise ValueError("nonfinite decoded yaw")
        return counts, yaw

    rows, all_counts, yaw_series = [], [], []
    for clip in chosen:
        for seed in seeds:
            for arm in arms:
                counts, yaw = trial(clip, seed, arm)
                row = {"clip": clip["clip"], "seed": seed, "arm": arm,
                       "yaw_deg_s": math.fsum(yaw) / steps}
                row.update({name: int(counts[indices].sum()) for name, indices in groups.items()})
                rows.append(row)
                if args.save_all:
                    all_counts.append(counts.astype(np.int32))
                yaw_series.append(yaw)
                print(json.dumps(row), f"{time.monotonic() - started:.1f}s", flush=True)
    replicate = None
    if not args.smoke:
        counts, yaw = trial(chosen[0], seeds[0], arms[0])
        replicate = bool(np.array_equal(counts, all_counts[0]) and yaw == yaw_series[0])
        print("replicate identical:", replicate, flush=True)
    else:
        print("smoke: one trial, 0.20 s, repeat skipped", flush=True)

    if args.save_all:
        np.savez_compressed(args.output / "all_counts.npz", counts=np.asarray(all_counts),
                            neuron_ids=np.asarray(brain.neuron_ids, dtype=str),
                            yaw_deg_s=np.asarray(yaw_series))
    result = {"manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
              "clips_sha256": hashlib.sha256(clip_bytes).hexdigest(),
              "weights_sha256": state["weights_sha256"], "smoke": args.smoke,
              "dt_s": DT, "steps": steps, "pre_steps": pre_steps, "replicate_identical": replicate,
              "groups": {name: indices.tolist() for name, indices in groups.items()}, "rows": rows}
    (args.output / "trials.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return int(replicate is False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    select = modes.add_parser("select")
    select.add_argument("--root", type=Path, default=Path.cwd())
    select.add_argument("--output", type=Path, required=True)
    replay = modes.add_parser("run")
    replay.add_argument("--clips", type=Path, required=True)
    replay.add_argument("--clip-ids", type=int, choices=CLIPS, nargs="+", required=True)
    replay.add_argument("--output", type=Path, required=True)
    replay.add_argument("--save-all", action="store_true", required=True)
    replay.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.mode == "select":
        frozen = select_clips(args.root)
        with args.output.open("x", encoding="utf-8") as output:
            output.write(json.dumps(frozen, indent=2) + "\n")
        for clip in frozen["clips"]:
            print(clip["clip"], f"start={clip['start_step'] * DT:.2f}s", clip["sha256"])
        return 0
    if len(set(args.clip_ids)) != len(args.clip_ids) or (args.smoke and args.clip_ids != [CLIPS[0]]):
        parser.error("clip IDs must be unique, and the smoke is restricted to clip 24000")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
