"""Apply the registered constant-input rule and the amended arena replay rule."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from flywire_sides_run import CLIPS, CLIPS_SHA256, CONSTANT_ARMS, LEVELS, MANIFEST, RELAYS, RUN, SEEDS

from arena_replay_score import describe, load_worker, score_clip
import arena_replay as replay

REFERENCE = {0.044: (3.3125, 1.92245502764911), 0.17: (0.5625, 3.72323783822629)}
COUNT_GROUPS = tuple(f"{name}_{side}" for name in ("ORN", "DNa01", "DNa02", *RELAYS)
                     for side in replay.SIDES)


def load_constant(path, level, manifest_hash):
    run = json.loads((path / "trials.json").read_bytes())
    header = {"manifest_sha256": manifest_hash, "smoke": False, "dt_s": replay.DT,
              "steps": 100, "pre_steps": 0, "replicate_identical": True}
    if any(run.get(name) != value for name, value in header.items()):
        raise ValueError(f"{path}: incompatible run metadata or failed repeat")
    rows = run["rows"]
    keys = [(row["level"], row["seed"], row["arm"]) for row in rows]
    expected = {(level, seed, arm) for seed in SEEDS for arm in CONSTANT_ARMS}
    if len(keys) != len(expected) or set(keys) != expected:
        raise ValueError(f"{path}: missing, duplicate or unexpected trial")
    with np.load(path / "all_counts.npz", allow_pickle=False) as saved:
        ids, counts, yaw = saved["neuron_ids"], saved["counts"], saved["yaw_deg_s"]
    if (ids.ndim != 1 or len(np.unique(ids)) != len(ids)
            or counts.shape != (len(rows), len(ids)) or counts.dtype.kind not in "ui"
            or (counts < 0).any() or yaw.shape != (len(rows), 100) or not np.isfinite(yaw).all()):
        raise ValueError(f"{path}: invalid counts or yaw array")
    groups = run["groups"]
    if set(groups) != set(COUNT_GROUPS):
        raise ValueError(f"{path}: incomplete count groups")
    used = set()
    for name, indices in groups.items():
        if (not indices or len(set(indices)) != len(indices) or used.intersection(indices)
                or any(type(i) is not int or not 0 <= i < len(ids) for i in indices)):
            raise ValueError(f"{path}: invalid count indices for {name}")
        used.update(indices)
        if counts[:, indices].sum(axis=1).tolist() != [row[name] for row in rows]:
            raise ValueError(f"{path}: saved counts do not match the table for {name}")
    if any(math.fsum(series) / 100 != row["yaw_deg_s"] for series, row in zip(yaw, rows, strict=True)):
        raise ValueError(f"{path}: saved yaw does not match the trial table")
    return {(row["seed"], row["arm"]): row for row in rows}, (run["weights_sha256"], ids.tolist(), groups)


def paired(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def exceeds_sd(stats):
    return stats["mean"] > stats["sd"]


def score_level(level, rows, groups):
    def values(arm, key):
        return [rows[seed, arm][key] for seed in SEEDS]

    def turn_side(arm, side):
        return [rows[seed, arm][f"DNa01_{side}"] + rows[seed, arm][f"DNa02_{side}"]
                for seed in SEEDS]

    def lateral(arm, kind):
        if kind == "turn":
            return paired(turn_side(arm, "left"), turn_side(arm, "right"))
        return paired(values(arm, f"{kind}_left"), values(arm, f"{kind}_right"))

    receptors = {side: len(groups[f"ORN_{side}"]) for side in replay.SIDES}
    input_checks = {}
    per_receptor = {}
    for side, opposite in (("left", "right"), ("right", "left")):
        key = f"ORN_{side}"
        comparisons = ((side, "none"), ("both", "none"), (side, opposite))
        for arm, control in comparisons:
            stats = describe(paired(values(arm, key), values(control, key)))
            input_checks[f"{side}:{arm}-{control}"] = {**stats, "pass": exceeds_sd(stats)}
        per_receptor[side] = [count / receptors[side] for count in values("both", key)]
    input_ok = all(check["pass"] for check in input_checks.values())

    report = {}
    for arm in CONSTANT_ARMS:
        metrics = {key: values(arm, key) for key in (*COUNT_GROUPS, "yaw_deg_s")}
        for side in replay.SIDES:
            metrics[f"turn_{side}"] = turn_side(arm, side)
        report[arm] = {key: describe(series) for key, series in metrics.items()}
        for kind in ("DNa01", "DNa02", "turn"):
            effect = lateral(arm, kind)
            report[arm][f"{kind}_L_minus_R"] = describe(effect)
            report[arm][f"{kind}_L_minus_R_vs_air"] = describe(paired(effect, lateral("none", kind)))
        report[arm]["yaw_vs_air_deg_s"] = describe(paired(metrics["yaw_deg_s"], values("none", "yaw_deg_s")))

    lean = report["both"]["DNa02_L_minus_R_vs_air"]
    lean["se"] = lean["sd"] / math.sqrt(lean["n"])
    male_mean, male_sd = REFERENCE[level]
    # Amendment 1 (before any full run): t(15)=2.131 screen; "smaller than male" is descriptive only.
    lean_ok = abs(lean["mean"]) <= 2.131 * lean["se"]
    lean["smaller_than_male"] = abs(lean["mean"]) < abs(male_mean)
    direction = {"left": describe(lateral("left", "turn")),
                 "right": describe(paired(turn_side("right", "right"), turn_side("right", "left"))),
                 "swap": describe(paired(lateral("left", "turn"), lateral("right", "turn")))}
    swap_ok = all(exceeds_sd(stats) for stats in direction.values())
    return {"level": level, "receptors_per_side": receptors,
            "both_spikes_per_receptor": {**{side: describe(series) for side, series in per_receptor.items()},
                "L_minus_R": describe(paired(per_receptor["left"], per_receptor["right"]))},
            "input": input_checks, "input_pass": input_ok, "arms": report,
            "lean": lean, "male_reference": {"n": 16, "mean": male_mean, "sd": male_sd},
            "lean_pass": lean_ok, "turn_ipsi_minus_contra": direction, "swap_pass": swap_ok,
            "verdict": "INPUT FAILED" if not input_ok else "PASS" if lean_ok and swap_ok else "FAIL"}


def constant_score(run_dir, manifest_hash):
    scores = []
    metadata = []
    for level in LEVELS:
        rows, meta = load_constant(run_dir / f"level-{level:g}", level, manifest_hash)
        metadata.append(meta)
        scores.append(score_level(level, rows, meta[2]))
    if metadata[0] != metadata[1]:
        raise ValueError("constant workers used different weights, neurons or groups")
    return {"manifest_sha256": manifest_hash, "weights_sha256": metadata[0][0],
            "levels": scores, "overall_pass": all(s["verdict"] == "PASS" for s in scores)}


def replay_score(run_dir, clip_path, manifest_hash):
    frozen = clip_path.read_bytes()
    if hashlib.sha256(frozen).hexdigest() != CLIPS_SHA256:
        raise ValueError("frozen clips differ from the registered arena replay")
    left, left_meta = load_worker(run_dir / "worker-1", replay.CLIPS[:2], manifest_hash, CLIPS_SHA256)
    right, right_meta = load_worker(run_dir / "worker-2", replay.CLIPS[2:], manifest_hash, CLIPS_SHA256)
    if left_meta != right_meta:
        raise ValueError("replay workers used different weights, neurons or groups")
    scores = [score_clip(clip, left | right) for clip in json.loads(frozen)["clips"]]
    passed = sum(score["pass"] for score in scores)
    return {"manifest_sha256": manifest_hash, "weights_sha256": left_meta[0],
            "clips_sha256": CLIPS_SHA256, "clips_passed": passed, "required": 3,
            "clips": scores, "overall_pass": passed >= 3}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("constant", "replay"))
    parser.add_argument("--run-dir", type=Path, default=RUN)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--clips", type=Path, default=CLIPS)
    args = parser.parse_args()
    manifest_hash = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    if args.mode == "constant":
        result = constant_score(args.run_dir, manifest_hash)
        for level in result["levels"]:
            print(f"level {level['level']:g} {level['verdict']}")
    else:
        result = replay_score(args.run_dir, args.clips, manifest_hash)
        for clip in result["clips"]:
            reason = "PASS" if clip["pass"] else "FAIL" if clip["input_pass"] else "INPUT TOO SMALL TO TEST"
            print(f"clip {clip['clip']} {reason}")
    path = args.run_dir / f"{args.mode}-summary.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{args.mode} overall {'PASS' if result['overall_pass'] else 'FAIL'} | {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
