#!/usr/bin/env python3
"""Step 2b: measured resting firing on the wind path into the compass (runs/wind-baseline/PLAN.md).

Background drive (labelled stand-in, owner-approved "only where needed, measured rates") on
WL-L (FlyWire LAL138, 31 Hz), ER1 (4.5 Hz) and ER3a (5.2 Hz) (Okubo et al. 2020), then the same
open-loop wind test as runs/wind-sub.

    uv run --frozen python scripts/wind_baseline_test.py calibrate
    uv run --frozen python scripts/wind_baseline_test.py run --seed 410
    uv run --frozen python scripts/wind_baseline_test.py judge
"""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wind_sub_test as ws

ROOT = Path("runs/wind-baseline")
WEIGHT_MV = 2.0  # per input event; hand-set, as the walking stand-in (parts.WalkingStateDrive)
TARGET_HZ = {"LAL138": 31.0, "ER1": 4.5, "ER3a": 5.2}  # Okubo et al. 2020, Results
TYPES = {"LAL138": ["LAL138"], "ER1": ws.GROUPS["ER1"], "ER3a": ws.GROUPS["ER3a"]}
GROUPS = ws.GROUPS | {"LAL138": ["LAL138"]}
EXPECTED = {
    (g, s): (270 if s == "left" else 90) for g in ("ER1", "LAL138") for s in ("left", "right")
}
CAL_SEED = 409
CAL_S, CAL_SETTLE_S = 2.0, 0.3


def setup():
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import FastBrain

    table = al.load_annotations(ws.DATASET)
    ct = table.cell_type.fillna("")
    members = {k: sorted(table.index[ct.isin(v)]) for k, v in TYPES.items()}
    all_ids = pd.read_csv(ws.DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    return table, members, all_ids, FastBrain


def background(brain, members, rates, types=None):
    """Apply the drive weight (cleared by every reset) and return the stimulus rates."""
    stim = {}
    for k in types or TYPES:
        brain.set_drive_weight(members[k], WEIGHT_MV, label=f"measured rest firing {k}")
        stim.update(dict.fromkeys(members[k], rates[k]))
    return stim


def calibrate() -> dict:
    _table, members, all_ids, FastBrain = setup()
    brain = FastBrain(ws.DATASET, all_ids, seed=CAL_SEED)
    idx = {k: np.array([brain._index[x] for x in v]) for k, v in members.items()}
    rates = dict.fromkeys(TYPES, 650.0)  # 2 mV x 650 Hz x 5 ms = 6.5 mV mean, just under threshold
    lo, hi = dict.fromkeys(TYPES, 0.0), dict.fromkeys(TYPES, math.inf)
    history = []
    for it in range(14):
        brain.reset(seed=CAL_SEED)
        stim = background(brain, members, rates)
        counts = dict.fromkeys(TYPES, 0)
        steps = round(CAL_S / 0.1)
        for k in range(steps):
            brain.step(0.1, stim)
            if (k + 1) * 0.1 > CAL_SETTLE_S + 1e-9:
                for name, ix in idx.items():
                    counts[name] += int(brain.last_all_counts[ix].sum())
        got = {k: counts[k] / len(idx[k]) / (CAL_S - CAL_SETTLE_S) for k in TYPES}
        history.append({"iteration": it, "input_hz": dict(rates), "firing_hz": got})
        print(json.dumps(history[-1]), flush=True)
        if all(abs(got[k] - TARGET_HZ[k]) <= 0.15 * TARGET_HZ[k] for k in TYPES):
            break
        for k in TYPES:
            if got[k] < TARGET_HZ[k]:
                lo[k] = rates[k]
            else:
                hi[k] = rates[k]
            if math.isinf(hi[k]):
                rates[k] = rates[k] * 1.3
            elif lo[k] == 0.0:
                rates[k] = rates[k] / 1.3
            else:
                rates[k] = math.sqrt(lo[k] * hi[k])
            rates[k] = min(rates[k], 9000.0)
    out = {
        "weight_mV": WEIGHT_MV,
        "target_hz": TARGET_HZ,
        "input_hz": history[-1]["input_hz"],
        "firing_hz": history[-1]["firing_hz"],
        "within_15pct": all(
            abs(history[-1]["firing_hz"][k] - TARGET_HZ[k]) <= 0.15 * TARGET_HZ[k] for k in TYPES
        ),
        "history": history,
        "neurons": {k: len(v) for k, v in members.items()},
    }
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "calibration.json").write_text(json.dumps(out, indent=1), "utf-8")
    return out


def run(seed: int) -> None:
    from fly_reembodiment.senses import WindSense, jo_wind_ids

    cal = json.loads((ROOT / "calibration.json").read_text("utf-8"))
    rates = cal["input_hz"]
    table, members, all_ids, FastBrain = setup()
    ct = table.cell_type.fillna("")
    g = {}
    for name, types in GROUPS.items():
        for side in ("left", "right"):
            g[f"{name}_{side}"] = sorted(table.index[ct.isin(types) & (table.side == side)])
    circuit = json.loads(Path("configs/circuits/olfactory_vinegar6_v783.json").read_text("utf-8"))
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    wind = WindSense(jo_wind_ids(table), ws.WIND_HZ)
    brain = FastBrain(ws.DATASET, all_ids, seed=seed)
    idx = {k: np.array([brain._index[x] for x in v], dtype=int) for k, v in g.items()}
    out = ROOT / f"seed{seed}"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    variants = [("full", 0, None), ("full", 1, None), ("no_wll", 0, ["ER1", "ER3a"])]
    for variant, odor, types in variants:
        for w in (None, *ws.DIRS):
            brain.reset(seed=seed)
            stim = background(brain, members, rates, types)
            if odor:
                stim.update(dict.fromkeys(orn, ws.ODOR_HZ))
            if w is not None:
                stim.update(wind.stimulus(math.radians(w), 0.0))
            t0 = time.perf_counter()
            v_sum = dict.fromkeys(idx, 0.0)
            counts = dict.fromkeys(idx, 0)
            n_avg = 0
            for k in range(round(ws.DURATION_S / ws.CHUNK_S)):
                brain.step(ws.CHUNK_S, stim)
                if (k + 1) * ws.CHUNK_S <= ws.SETTLE_S + 1e-9:
                    continue
                v = brain.state_snapshot()["voltage_mV"]
                c = brain.last_all_counts
                for name, ix in idx.items():
                    v_sum[name] += float(v[ix].mean())
                    counts[name] += int(c[ix].sum())
                n_avg += 1
            window = n_avg * ws.CHUNK_S
            row = {"seed": seed, "variant": variant, "odor": odor, "wind": w}
            for name, ix in idx.items():
                row[f"{name}_dv_mV"] = v_sum[name] / n_avg - ws.V_REST_MV
                row[f"{name}_hz"] = counts[name] / len(ix) / window
            rows.append(row)
            print(
                json.dumps(
                    {
                        "seed": seed,
                        "variant": variant,
                        "odor": odor,
                        "wind": w,
                        "wall_s": round(time.perf_counter() - t0, 1),
                    }
                ),
                flush=True,
            )
    (out / "rows.json").write_text(json.dumps(rows, indent=1), "utf-8")


def judge() -> dict:
    rows = []
    for f in sorted(ROOT.glob("seed*/rows.json")):
        rows += json.loads(f.read_text("utf-8"))
    seeds = sorted({r["seed"] for r in rows})
    names = sorted({k[: -len("_hz")] for k in rows[0] if k.endswith("_hz")})
    out = {"seeds": seeds, "tuning": {}, "rules": {}, "rest_hz": {}}
    for variant, odor in (("full", 0), ("full", 1), ("no_wll", 0)):
        for name in names:
            per = []
            for s in seeds:
                by = {
                    r["wind"]: r
                    for r in rows
                    if r["seed"] == s and r["odor"] == odor and r["variant"] == variant
                }
                amp_r, pref_r = ws.harmonic({d: by[d][f"{name}_hz"] for d in ws.DIRS})
                amp_v, pref_v = ws.harmonic({d: by[d][f"{name}_dv_mV"] for d in ws.DIRS})
                per.append(
                    {
                        "seed": s,
                        "hz_none": round(by[None][f"{name}_hz"], 2),
                        "hz_tuning": round(amp_r, 2),
                        "hz_pref_deg": round(pref_r),
                        "dv_tuning_mV": round(amp_v, 3),
                        "dv_pref_deg": round(pref_v),
                        "hz_by_wind": {d: round(by[d][f"{name}_hz"], 2) for d in ws.DIRS},
                    }
                )
            out["tuning"][f"{variant}/odor{odor}/{name}"] = per
    for k, target in TARGET_HZ.items():
        rest = [
            p["hz_none"]
            for side in ("left", "right")
            for p in out["tuning"][f"full/odor0/{k}_{side}"]
        ]
        out["rest_hz"][k] = {
            "target": target,
            "mean": round(float(np.mean(rest)), 2),
            "within_25pct": bool(abs(np.mean(rest) - target) <= 0.25 * target),
        }
    need = {"ER1": 1.0, "LAL138": 3.0}
    for (grp, side), expected in EXPECTED.items():
        per = out["tuning"][f"full/odor0/{grp}_{side}"]
        ok = [
            p["hz_tuning"] >= need[grp] and ws.angle_diff(p["hz_pref_deg"], expected) <= 90
            for p in per
        ]
        out["rules"][f"{grp}_{side}"] = {
            "expected_pref_deg": expected,
            "seeds_ok": int(sum(ok)),
            "met": bool(sum(ok) >= 3),
        }
    out["met"] = all(v["met"] for v in out["rules"].values())
    (ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    brief = {k: v for k, v in out.items() if k != "tuning"}
    brief["tuning_mean"] = {
        k: {
            "hz_none": round(float(np.mean([p["hz_none"] for p in per])), 2),
            "hz_tuning": round(float(np.mean([p["hz_tuning"] for p in per])), 2),
            "hz_pref_deg": [p["hz_pref_deg"] for p in per],
        }
        for k, per in out["tuning"].items()
        if any(x in k for x in ("ER1", "ER3a", "LAL138", "EPG", "PFL3", "DNa02", "PFNa", "LNO"))
    }
    print(json.dumps(brief, indent=1))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("calibrate")
    r = sub.add_parser("run")
    r.add_argument("--seed", type=int, required=True)
    sub.add_parser("judge")
    sub.add_parser("jobs")
    a = p.parse_args()
    if a.cmd == "jobs":
        for s in range(410, 414):
            print(f"wb{s}|uv run --frozen python scripts/wind_baseline_test.py run --seed {s}")
        return 0
    {"calibrate": calibrate, "run": lambda: run(a.seed), "judge": judge}[a.cmd]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
