#!/usr/bin/env python3
"""Direct stimulation of DNa02 in the closed-loop body, judged against the measured relation
(runs/motor-steer/PLAN.md).

    uv run --frozen python scripts/motor_steer_test.py jobs > runs/motor-steer/jobs.txt
    uv run --frozen python scripts/run_batch.py runs/motor-steer/jobs.txt runs/motor-steer/logs --parallel 4
    uv run --frozen python scripts/motor_steer_test.py judge --root runs/motor-steer

The fly walks straight for 1.2 s with every steering neuron forced at a resting walking rate, then
(``start_s`` to ``stop_s``) the left DNa02 (or another neuron) gets extra spikes. The brain's
steering readout is ``MeasuredSteeringReadout``; nothing else decides turning.
"""

import argparse
import json
import math
import sys
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
BASE_HZ = (
    40.0  # resting walking rate of DNa01/DNa02 (hand-set; real mean 30-60 spikes/s, UNVERIFIED)
)
START_S, STOP_S, DURATION_S = 1.2, 2.6, 3.4
SEEDS = (910, 911, 912)
V2_SEEDS = tuple(range(930, 936))  # runs/motor-steer/PLAN2.md
V2_ARMS = ("none", "L100", "seesaw")
CAP_DEG_S = 279.0  # 199 deg/s per drive unit x (1 + max_reverse 0.4)
# arm -> (list of (group, side, rate_hz) during the stimulus, shuffled connectome?)
ARMS = {
    "none": ([], False),
    "L25": ([("DNa02", "left", BASE_HZ + 25)], False),
    "L50": ([("DNa02", "left", BASE_HZ + 50)], False),
    "L100": ([("DNa02", "left", BASE_HZ + 100)], False),
    "seesaw": ([("DNa02", "left", BASE_HZ + 50), ("DNa02", "right", 0.0)], False),
    "oDN1": ([("oDN1", "left", 100.0), ("oDN1", "right", 100.0)], False),
    "L50scrambled": ([("DNa02", "left", BASE_HZ + 50)], True),
}
# requested yaw rate (deg/s) from the measured gain 4 (deg/s)/(spike/s) x difference, capped by the body
PREDICTED = {
    "none": 0.0,
    "L25": 100.0,
    "L50": 199.0,
    "L100": CAP_DEG_S,
    "seesaw": CAP_DEG_S,
    "oDN1": 0.0,
    "L50scrambled": 199.0,
}


def config(arm: str, seed: int) -> dict:
    c = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    plan, scrambled = ARMS[arm]
    groups = [[g, s] for g in ("DNa01", "DNa02") for s in ("left", "right")]
    c.update(
        engine="fast",
        seed=seed,
        video=False,
        max_duration_s=DURATION_S,
        foods_mm=[[300.0, 0.0]],  # far away: no odor, no food
        brain_balance=True,
        ipsi_boost=1.4,
        antennal_lobe="cut",
        receptor_factor=0.16,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        drop_one_sided=True,
        dn_drive_hz=0.0,  # the forced baseline below plays the walking-state role
        encoder="hill",
        encoder_ec50=0.2,
        steer_scale_hz=20.0,
        steer_tau_s=0.3,
        motor_mapping="measured",
        direct_stim={
            "baseline": {"groups": groups, "rate_hz": BASE_HZ},
            "plan": [
                {"group": g, "side": s, "rate_hz": r, "start_s": START_S, "stop_s": STOP_S}
                for g, s, r in plan
            ],
        },
    )
    if scrambled:
        c["shuffled_seed"] = 1
    return c


def jobs(version: str = "v1") -> int:
    arms, seeds = (ARMS, SEEDS) if version == "v1" else (V2_ARMS, V2_SEEDS)
    for arm in arms:
        for seed in seeds:
            print(
                f"{arm}-{seed}|uv run --frozen python scripts/motor_steer_test.py run "
                f"--arm {arm} --seed {seed} --root runs/motor-steer"
            )
    return 0


def run(args) -> int:
    from fly_reembodiment import foraging

    out = args.root / f"{args.arm}-{args.seed}"
    metrics = foraging.run_food_seeking(config(args.arm, args.seed), out, DATASET)
    print(args.arm, args.seed, "steps", metrics["simulated_s"], flush=True)
    return 0


def trial(folder: Path) -> dict:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open(encoding="utf-8")]
    t = np.array([r["input_time_s"] for r in rows]) + 0.02  # the row's step ends at t + dt
    yaw = np.degrees(np.unwrap([r["yaw_rad"] for r in rows]))
    steady = (t >= START_S + 0.7) & (t <= STOP_S)
    rate = np.gradient(yaw, t)
    base = yaw[np.searchsorted(t, START_S) - 1]
    after = yaw - base
    idx = np.flatnonzero(t >= START_S)
    onset_window = idx[t[idx] <= START_S + 0.4]
    change_400ms = float(after[onset_window[-1]])
    steady_rate = float((yaw[steady][-1] - yaw[steady][0]) / (t[steady][-1] - t[steady][0]))
    pre = (t >= 0.6) & (t <= START_S)
    pre_rate = float((yaw[pre][-1] - yaw[pre][0]) / (t[pre][-1] - t[pre][0]))
    smooth = np.convolve(rate, np.ones(5) / 5, mode="same")
    half = 0.5 * steady_rate
    hit = [
        k for k in idx if (smooth[k] - pre_rate) * np.sign(steady_rate or 1) >= abs(half - pre_rate)
    ]
    t_half = float(t[hit[0]] - START_S) if hit and abs(steady_rate - pre_rate) > 20 else None
    t15 = next((float(t[k] - START_S) for k in idx if abs(after[k]) >= 15.0), None)
    return {
        "steady_deg_s": steady_rate,
        "pre_deg_s": pre_rate,
        "change_400ms_deg": change_400ms,
        "time_to_half_s": t_half,
        "time_to_15deg_s": t15,
        "forward_mm_s": float(
            np.linalg.norm(
                np.array(rows[-1]["position_mm"][:2]) - np.array(rows[0]["position_mm"][:2])
            )
            / (t[-1] - t[0])
        ),
        "upright": float(np.mean([r["upright_cosine"] > 0.5 for r in rows])),
    }


def judge(args) -> int:
    res = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for seed in SEEDS:
            folder = args.root / f"{arm}-{seed}"
            if (folder / "trace.jsonl").exists() and (folder / "metrics.json").exists():
                res[arm][seed] = trial(folder)
    mean = {
        arm: float(np.mean([v["steady_deg_s"] - v["pre_deg_s"] for v in res[arm].values()]))
        if res[arm]
        else math.nan
        for arm in ARMS
    }
    rules = {}

    def close(arm):
        tol = max(0.3 * PREDICTED[arm], 30.0)
        return abs(mean[arm] - PREDICTED[arm]) <= tol

    rules["R1_dose_within_30pct_or_30deg_s"] = {
        a: close(a) for a in ("L25", "L50", "L100", "seesaw")
    }
    rules["R2_monotone_none<L25<L50<L100"] = bool(
        mean["none"] + 30 <= mean["L25"]
        and mean["L25"] + 30 <= mean["L50"]
        and mean["L50"] + 30 <= mean["L100"]
    )
    rules["R3_saccade_over_200deg_s_in_2_of_3"] = {
        a: sum((v["steady_deg_s"] - v["pre_deg_s"]) > 200 for v in res[a].values()) >= 2
        for a in ("L100", "seesaw")
    }
    rules["R4_controls_under_30deg_s"] = {a: abs(mean[a]) < 30 for a in ("none", "oDN1")} | {
        "L50scrambled_like_L50": close("L50scrambled")
    }
    rules["R5_15deg_within_400ms_of_onset_in_2_of_3"] = {
        a: sum(
            v["time_to_15deg_s"] is not None and v["time_to_15deg_s"] <= 0.4
            for v in res[a].values()
        )
        >= 2
        for a in ("L100", "seesaw")
    }
    flat = [v for r in rules.values() for v in (r.values() if isinstance(r, dict) else [r])]
    out = {
        "mean_steady_minus_pre_deg_s": mean,
        "predicted_deg_s": PREDICTED,
        "trials": res,
        "rules": rules,
        "all_met": bool(all(flat)),
    }
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {k: out[k] for k in ("mean_steady_minus_pre_deg_s", "rules", "all_met")}, indent=1
        )
    )
    return 0


def judge_v2(args) -> int:
    """PLAN2: L100 and seesaw repeated on 6 new seeds against the body's saturation (239 deg/s)."""
    res = {}
    for arm in V2_ARMS:
        res[arm] = {}
        for seed in V2_SEEDS:
            folder = args.root / f"{arm}-{seed}"
            if (folder / "trace.jsonl").exists() and (folder / "metrics.json").exists():
                res[arm][seed] = trial(folder)
    delta = {a: [v["steady_deg_s"] - v["pre_deg_s"] for v in res[a].values()] for a in V2_ARMS}
    mean = {a: float(np.mean(d)) if d else math.nan for a, d in delta.items()}
    rules = {
        "V1_mean_steady_yaw_180_to_300_for_L100_and_seesaw": {
            a: bool(180.0 <= mean[a] <= 300.0) for a in ("L100", "seesaw")
        },
        "V2_none_mean_abs_below_30": bool(abs(mean["none"]) < 30.0),
        "V3_15deg_within_400ms_in_at_least_4_of_6": {
            a: sum(
                v["time_to_15deg_s"] is not None and v["time_to_15deg_s"] <= 0.4
                for v in res[a].values()
            )
            >= 4
            for a in ("L100", "seesaw")
        },
        "V4_more_than_200_deg_s_in_at_least_3_of_6": {
            a: sum(d > 200 for d in delta[a]) >= 3 for a in ("L100", "seesaw")
        },
    }
    flat = [v for r in rules.values() for v in (r.values() if isinstance(r, dict) else [r])]
    out = {
        "mean_steady_minus_pre_deg_s": mean,
        "per_seed_deg_s": {a: [round(x, 1) for x in d] for a, d in delta.items()},
        "trials": res,
        "rules": rules,
        "all_met": bool(all(flat)),
    }
    (args.root / "summary_v2.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {
                k: out[k]
                for k in ("mean_steady_minus_pre_deg_s", "per_seed_deg_s", "rules", "all_met")
            },
            indent=1,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    jb = sub.add_parser("jobs")
    jb.add_argument("--version", choices=("v1", "v2"), default="v1")
    r = sub.add_parser("run")
    r.add_argument("--arm", choices=list(ARMS), required=True)
    r.add_argument("--seed", type=int, required=True)
    r.add_argument("--root", type=Path, required=True)
    j = sub.add_parser("judge")
    j.add_argument("--root", type=Path, required=True)
    j2 = sub.add_parser("judge-v2")
    j2.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    table = {
        "jobs": lambda a: jobs(a.version),
        "run": run,
        "judge": judge,
        "judge-v2": judge_v2,
    }
    return table[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
