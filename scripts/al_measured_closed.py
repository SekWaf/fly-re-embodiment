#!/usr/bin/env python3
"""Closed-loop runaway check of the measured smell input and antennal lobe (runs/al-measured).

The walking fly in the plume scene (as the walking runs), 10 s, with the measured receptor
input (orn.OrnSense) and an antennal-lobe arm; the activity monitor records the whole brain's
mean rate and the vinegar relay, excitatory local neuron and FB5AB rates every 20 ms.

    uv run --frozen python scripts/al_measured_closed.py run --arm mech --seed 920
    uv run --frozen python scripts/al_measured_closed.py summary --root runs/al-measured/closed
"""

import argparse
import json
import sys
import tomllib
from pathlib import Path

import numpy as np

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/al-measured/closed")


def arms() -> dict:
    """Arm name -> config overrides; set by the pre-registered plan (see PLAN.md)."""
    spec = json.loads(Path("runs/al-measured/arms.json").read_text("utf-8"))
    return spec["closed_arms"]


def config(arm: str, seed: int) -> dict:
    c = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    c.update(
        engine="fast",
        seed=seed,
        video=False,
        max_duration_s=10.0,
        foods_mm=[[10.0, 0.0], [10.0, 6.0]],
        brain_balance=True,
        ipsi_boost=1.4,
        drop_one_sided=True,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        navigation="plume",
        dn_drive_hz=400.0,
        steer_scale_hz=20.0,
        steer_tau_s=0.3,
        orn_model="measured",
        orn_spontaneous_hz=8.0,
        activity_monitor=True,
    )
    c.update(arms()[arm])
    return c


def run(arm: str, seed: int) -> None:
    from fly_reembodiment import foraging

    out = ROOT / f"{arm}{seed}"
    metrics = foraging.run_food_seeking(config(arm, seed), out, DATASET)
    print(arm, seed, "foods", metrics["foods_found"], flush=True)


def summary(root: Path, limit_hz: float) -> dict:
    res = {}
    for folder in sorted(p for p in root.iterdir() if (p / "trace.jsonl").exists()):
        rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
        rows = [r for r in rows if "brain_mean_hz" in r]
        brain = np.array([r["brain_mean_hz"] for r in rows])
        window = 50  # 1 s of 20 ms steps
        smooth = np.convolve(brain, np.ones(window) / window, mode="valid")
        res[folder.name] = {
            "steps": len(rows),
            "brain_mean_hz": float(brain.mean()),
            "brain_peak_1s_hz": float(smooth.max()),
            "pn_vinegar_hz_mean": float(np.mean([r["pn_vinegar_hz"] for r in rows])),
            "fb5ab_hz_mean": float(np.mean([r["fb5ab_hz"] for r in rows])),
            "alln_excitatory_hz_mean": float(np.mean([r["alln_excitatory_hz"] for r in rows])),
            "runaway": bool(smooth.max() > limit_hz),
        }
    (root / "summary.json").write_text(json.dumps(res, indent=1), "utf-8")
    print(json.dumps(res, indent=1))
    return res


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arm", required=True)
    r.add_argument("--seed", type=int, required=True)
    s = sub.add_parser("summary")
    s.add_argument("--root", type=Path, default=ROOT)
    s.add_argument("--limit-hz", type=float, default=2.0)
    args = parser.parse_args()
    if args.cmd == "run":
        run(args.arm, args.seed)
    else:
        summary(args.root, args.limit_hz)
    return 0


if __name__ == "__main__":
    sys.exit(main())
