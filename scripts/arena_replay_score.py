#!/usr/bin/env python3
"""Score both completed workers against the arena-replay plan."""

import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path

import numpy as np

from arena_replay import ARMS, CLIPS, CLIP_STEPS, DT, MANIFEST, PRE_STEPS, SEEDS, SIDES

GROUPS = tuple(f"{name}_{side}" for name in ("ORN", "DNa01", "DNa02") for side in SIDES)


def describe(values):
    return {"n": len(values), "mean": statistics.mean(values), "sd": statistics.stdev(values)}


def load_worker(path, clip_ids, manifest_hash, clips_hash):
    run = json.loads((path / "trials.json").read_bytes())
    expected_header = {"manifest_sha256": manifest_hash, "clips_sha256": clips_hash,
                       "smoke": False, "dt_s": DT, "steps": CLIP_STEPS, "pre_steps": PRE_STEPS,
                       "replicate_identical": True}
    if any(run.get(key) != value for key, value in expected_header.items()):
        raise ValueError(f"{path}: incompatible run metadata or repeat check failed")
    expected = {(clip, seed, arm) for clip in clip_ids for seed in SEEDS for arm in ARMS}
    rows = run["rows"]
    keys = [(row["clip"], row["seed"], row["arm"]) for row in rows]
    if len(keys) != len(expected) or set(keys) != expected:
        raise ValueError(f"{path}: expected exactly one result per planned clip, seed and arm")
    with np.load(path / "all_counts.npz", allow_pickle=False) as saved:
        ids, counts, yaw = saved["neuron_ids"], saved["counts"], saved["yaw_deg_s"]
    if (ids.ndim != 1 or len(np.unique(ids)) != len(ids)
            or counts.shape != (len(rows), len(ids)) or counts.dtype.kind not in "ui"
            or (counts < 0).any() or yaw.shape != (len(rows), CLIP_STEPS)
            or not np.isfinite(yaw).all()):
        raise ValueError(f"{path}: malformed all-cell counts or yaw time series")
    groups = run["groups"]
    if set(groups) != set(GROUPS):
        raise ValueError(f"{path}: incomplete receptor or turn groups")
    used = set()
    for name, indices in groups.items():
        if (not indices or len(set(indices)) != len(indices) or used.intersection(indices)
                or any(type(i) is not int or not 0 <= i < len(ids) for i in indices)):
            raise ValueError(f"{path}: invalid count indices for {name}")
        used.update(indices)
        if counts[:, indices].sum(axis=1).tolist() != [row[name] for row in rows]:
            raise ValueError(f"{path}: saved counts do not match the table for {name}")
    if any(math.fsum(series) / CLIP_STEPS != row["yaw_deg_s"] for series, row in zip(yaw, rows)):
        raise ValueError(f"{path}: saved yaw does not match the trial table")
    return dict(zip(keys, rows)), (run["weights_sha256"], ids.tolist(), groups)


def score_clip(clip, rows):
    def values(arm, key):
        return [rows[clip["clip"], seed, arm][key] for seed in SEEDS]

    def difference(a, b):
        return describe([left - right for left, right in zip(a, b, strict=True)])

    evoked = {side: difference(values("equal", f"ORN_{side}"), values("air", f"ORN_{side}"))
              for side in SIDES}
    evoked_ok = all(metric["mean"] > 0 for metric in evoked.values())
    input_checks = {}
    for arm, strong, weak in ((ARMS[0], "left", "right"), (ARMS[1], "right", "left")):
        strong_key, weak_key = f"ORN_{strong}", f"ORN_{weak}"
        metrics = {
            "strong_minus_weak": difference(values(arm, strong_key), values(arm, weak_key)),
            "strong_minus_same_side_equal": difference(values(arm, strong_key), values("equal", strong_key)),
            "same_side_equal_minus_weak": difference(values("equal", weak_key), values(arm, weak_key)),
        }
        # Amendment 1 (before scoring): the cross-side raw count is descriptive only (unequal receptor
        # populations, 883 left vs 1343 right); the within-side checks gate, each needing a positive
        # paired mean larger than its own sample SD (rule 7).
        within = ("strong_minus_same_side_equal", "same_side_equal_minus_weak")
        input_checks[arm] = {"pass": all(metrics[k]["mean"] > 0 and metrics[k]["mean"] > metrics[k]["sd"]
                                         for k in within),
                             "cross_side_descriptive_only": True, **metrics}
    input_ok = evoked_ok and all(check["pass"] for check in input_checks.values())

    arm_metrics = {}
    for arm in ARMS:
        metrics = {key: describe(values(arm, key)) for key in (*GROUPS, "yaw_deg_s")}
        for side in SIDES:
            metrics[f"DNa01_plus_DNa02_{side}"] = describe([
                a + b for a, b in zip(values(arm, f"DNa01_{side}"), values(arm, f"DNa02_{side}"), strict=True)
            ])
        arm_metrics[arm] = metrics
    yaw_checks = {}
    for arm, sign in ((ARMS[0], 1), (ARMS[1], -1)):
        delta = difference(values(arm, "yaw_deg_s"), values("equal", "yaw_deg_s"))
        yaw_checks[arm] = {"yaw_vs_equal_deg_s": delta,
                           "points_toward_stronger": sign * arm_metrics[arm]["yaw_deg_s"]["mean"] > 0,
                           # Amendment 1: the shift from "equal" must itself point toward the stronger side.
                           "shift_toward_stronger": sign * delta["mean"] > 0,
                           "exceeds_paired_sd": abs(delta["mean"]) > delta["sd"]}
    # Amendment 1: swap contrast (rule 2): stronger-left yaw minus stronger-right yaw, per seed.
    swap = difference(values(ARMS[0], "yaw_deg_s"), values(ARMS[1], "yaw_deg_s"))
    swap_ok = swap["mean"] > 0 and swap["mean"] > swap["sd"]
    yaw_ok = swap_ok and all(check["points_toward_stronger"] and check["shift_toward_stronger"]
                             and check["exceeds_paired_sd"] for check in yaw_checks.values())
    return {"clip": clip["clip"], "start_s": clip["start_step"] * DT,
            "bilateral_mean_per_sample": describe([(left + right) / 2 for left, right in clip["odor"]]),
            "absolute_contrast_per_sample": describe([abs(left - right) for left, right in clip["odor"]]),
            "equal_minus_air_ORN": evoked, "equal_evokes_ORN_on_both_sides": evoked_ok,
            "input_checks": input_checks, "input_pass": input_ok, "arms": arm_metrics,
            "yaw_checks": yaw_checks, "swap_contrast_deg_s": swap, "swap_pass": swap_ok, "yaw_pass": yaw_ok, "pass": input_ok and yaw_ok}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=Path("runs/arena-replay"))
    args = parser.parse_args()
    frozen = (args.run_dir / "clips.json").read_bytes()
    clips = json.loads(frozen)["clips"]
    if tuple(clip["clip"] for clip in clips) != CLIPS:
        raise ValueError("missing or misordered frozen clips")
    manifest_hash = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
    clips_hash = hashlib.sha256(frozen).hexdigest()
    left, meta_left = load_worker(args.run_dir / "worker-1", CLIPS[:2], manifest_hash, clips_hash)
    right, meta_right = load_worker(args.run_dir / "worker-2", CLIPS[2:], manifest_hash, clips_hash)
    if meta_left != meta_right:
        raise ValueError("workers used different weights, neurons, or count groups")
    scores = [score_clip(clip, left | right) for clip in clips]
    passed = sum(score["pass"] for score in scores)
    summary = {"clips_passed": passed, "required": 3, "overall_pass": passed >= 3,
               "weights_sha256": meta_left[0], "manifest_sha256": manifest_hash, "clips_sha256": clips_hash,
               "clips": scores}
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for score in scores:
        print(f"clip {score['clip']} | input {'PASS' if score['input_pass'] else 'FAIL'}"
              f" | yaw {'PASS' if score['yaw_pass'] else 'FAIL'} | {'PASS' if score['pass'] else 'FAIL'}")
    print(f"overall {'PASS' if passed >= 3 else 'FAIL'} ({passed}/4 clips)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
