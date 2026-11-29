#!/usr/bin/env python3
"""Does stimulating the Roadrunner pair (RRN, FlyWire CB0257) make the brain-driven fly walk faster?
(runs/motor-speed/PLAN.md)

    uv run --frozen python scripts/motor_speed_test.py jobs > runs/motor-speed/jobs.txt
    uv run --frozen python scripts/run_batch.py runs/motor-speed/jobs.txt runs/motor-speed/logs --parallel 2
    uv run --frozen python scripts/motor_speed_test.py judge --root runs/motor-speed

The loop is the walking runs' loop (hand-made steering, walking-state background on DNa01/DNa02);
only the forward drive comes from the brain, through ``WalkingCommandReadout`` on DNg100, DNge018 and
DNge050 (the descending neurons the model's RRN-stimulation screen raised most, runs/motor-screen).
"""

import argparse
import json
import math
import sys
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
START_S, STOP_S, DURATION_S = 1.2, 2.8, 3.4
PRE = (0.6, START_S)
DURING = (1.9, STOP_S)
SEEDS = (920, 921, 922)
SPEED_TYPES = ["DNg100", "DNge018", "DNge050"]
ARMS = {  # arm -> (RRN rate Hz during the stimulus, scrambled connectome?)
    "none": (0.0, False),
    "R50": (50.0, False),
    "R100": (100.0, False),
    "R150": (150.0, False),
    "R150scrambled": (150.0, True),
}


def config(arm: str, seed: int) -> dict:
    c = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    rate, scrambled = ARMS[arm]
    plan = [
        {"group": "RRN", "side": s, "rate_hz": rate, "start_s": START_S, "stop_s": STOP_S}
        for s in ("left", "right")
        if rate > 0
    ]
    c.update(
        engine="fast",
        seed=seed,
        video=False,
        max_duration_s=DURATION_S,
        foods_mm=[[300.0, 0.0]],
        brain_balance=True,
        ipsi_boost=1.4,
        antennal_lobe="cut",
        receptor_factor=0.16,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        drop_one_sided=True,
        dn_drive_hz=400.0,
        encoder="hill",
        encoder_ec50=0.2,
        steer_scale_hz=20.0,
        steer_tau_s=0.3,
        speed_mapping="measured",
        speed_cell_types=SPEED_TYPES,
        command_rest_hz=0.0,
        speed_span_hz=25.0,
        direct_stim={"plan": plan},
    )
    if scrambled:
        c["shuffled_seed"] = 1
    return c


def jobs() -> int:
    for arm in ARMS:
        for seed in SEEDS:
            print(
                f"{arm}-{seed}|uv run --frozen python scripts/motor_speed_test.py run "
                f"--arm {arm} --seed {seed} --root runs/motor-speed"
            )
    return 0


def run(args) -> int:
    from fly_reembodiment import foraging

    out = args.root / f"{args.arm}-{args.seed}"
    foraging.run_food_seeking(config(args.arm, args.seed), out, DATASET)
    return 0


def window(rows, t, lo, hi):
    return [r for r, x in zip(rows, t, strict=True) if lo <= x <= hi]


def trial(folder: Path) -> dict:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open(encoding="utf-8")]
    t = np.array([r["input_time_s"] for r in rows]) + 0.02
    xy = np.array([r["position_mm"][:2] for r in rows])

    def speed(lo, hi):
        sel = (t >= lo) & (t <= hi)
        step = np.linalg.norm(np.diff(xy[sel], axis=0), axis=1)
        return float(step.sum() / (t[sel][-1] - t[sel][0]))

    yaw = np.degrees(np.unwrap([r["yaw_rad"] for r in rows]))
    sel = (t >= DURING[0]) & (t <= DURING[1])
    pre = speed(*PRE)
    during = speed(*DURING)
    return {
        "speed_pre_mm_s": pre,
        "speed_during_mm_s": during,
        "ratio": during / pre,
        "forward_drive_during": float(
            np.mean([r["forward_drive"] for r in window(rows, t, *DURING)])
        ),
        "command_hz_during": float(np.mean([r["command_hz"] for r in window(rows, t, *DURING)])),
        "yaw_deg_s_during": float((yaw[sel][-1] - yaw[sel][0]) / (t[sel][-1] - t[sel][0])),
        "upright": float(np.mean([r["upright_cosine"] > 0.5 for r in rows])),
    }


def judge(args) -> int:
    res = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for seed in SEEDS:
            folder = args.root / f"{arm}-{seed}"
            if (folder / "trace.jsonl").exists() and (folder / "metrics.json").exists():
                res[arm][seed] = trial(folder)
    ratio = {
        a: float(np.mean([v["ratio"] for v in res[a].values()])) if res[a] else math.nan
        for a in ARMS
    }
    hz = {
        a: float(np.mean([v["command_hz_during"] for v in res[a].values()])) if res[a] else math.nan
        for a in ARMS
    }
    rules = {
        "S1_R150_ratio_at_least_1.2_mean_and_1.15_in_2_of_3": bool(
            ratio["R150"] >= 1.2 and sum(v["ratio"] >= 1.15 for v in res["R150"].values()) >= 2
        ),
        "S2_ratio_increases_none<R50<R100<R150": bool(
            ratio["none"] < ratio["R50"] < ratio["R100"] < ratio["R150"]
        ),
        "S3_controls": {
            "none_ratio_0.85_to_1.15": bool(0.85 <= ratio["none"] <= 1.15),
            "scrambled_below_1.15_and_0.1_under_R150": bool(
                ratio["R150scrambled"] < 1.15 and ratio["R150scrambled"] <= ratio["R150"] - 0.1
            ),
        },
        "S4_command_neurons_rise_10hz_over_none_at_R150": bool(hz["R150"] - hz["none"] >= 10.0),
    }
    flat = [v for r in rules.values() for v in (r.values() if isinstance(r, dict) else [r])]
    out = {
        "mean_speed_ratio": ratio,
        "mean_command_hz": hz,
        "trials": res,
        "rules": rules,
        "all_met": bool(all(flat)),
    }
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {k: out[k] for k in ("mean_speed_ratio", "mean_command_hz", "rules", "all_met")},
            indent=1,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("jobs")
    r = sub.add_parser("run")
    r.add_argument("--arm", choices=list(ARMS), required=True)
    r.add_argument("--seed", type=int, required=True)
    r.add_argument("--root", type=Path, required=True)
    j = sub.add_parser("judge")
    j.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    return {"jobs": lambda a: jobs(), "run": run, "judge": judge}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
