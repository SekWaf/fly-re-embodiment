#!/usr/bin/env python3
"""Score docs/tracks/smell-balance-point-PLAN.md from runs/balance-point/p*/trials.json."""
import json
import sys
from pathlib import Path

import numpy as np

root = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/balance-point")
BASE = float(sys.argv[2]) if len(sys.argv) > 2 else 0.17
rows = []
for d in sorted(root.glob("p*/trials.json")):
    rows += json.loads(d.read_text(encoding="utf-8"))["rows"]
seeds = sorted({r["seed"] for r in rows})
by = {}
for r in rows:
    by.setdefault((r["arm"], r["seed"]), r)  # "none" appears in every part; identical (deterministic)


def arr(arm, key):
    return np.array([by[(arm, s)][key] for s in seeds], float)


def levels(arm):
    if arm == "none":
        return 0.0, 0.0
    if arm == "both":
        return BASE, BASE
    lv, rv = arm[1:].split("_R")
    return float(lv), float(rv)


none_sig = arr("none", "DNa02_left") - arr("none", "DNa02_right")
out = []
for arm in sorted({a for a, _ in by} - {"none"}, key=lambda a: (levels(a)[1] - levels(a)[0], levels(a)[1])):
    lv, rv = levels(arm)
    sig = arr(arm, "DNa02_left") - arr(arm, "DNa02_right") - none_sig
    se = sig.std(ddof=1) / np.sqrt(len(sig))
    out.append(dict(arm=arm, left=lv, right=rv, ratio_right_over_left=rv / lv if lv else float("inf"),
                    turn_signal=float(sig.mean()), se=float(se),
                    DNa02_L=float(arr(arm, "DNa02_left").mean()), DNa02_R=float(arr(arm, "DNa02_right").mean()),
                    receptor_L=float(arr(arm, "receptor_left").mean()), receptor_R=float(arr(arm, "receptor_right").mean()),
                    relay_L=float(arr(arm, "relay_DM1_VA2_left").mean()), relay_R=float(arr(arm, "relay_DM1_VA2_right").mean()),
                    CB0683_L=float(arr(arm, "CB0683_left").mean()), CB0683_R=float(arr(arm, "CB0683_right").mean()),
                    turns="right" if sig.mean() < -2 * se else "left" if sig.mean() > 2 * se else "neither"))
right_side = [o for o in out if 1 < o["ratio_right_over_left"] < float("inf")]
left_side = [o for o in out if 0 < o["ratio_right_over_left"] < 1]
bp_right = min((o["ratio_right_over_left"] for o in right_side if o["turns"] == "right"), default=None)
bp_left = min((o["left"] / o["right"] for o in left_side if o["turns"] == "left"), default=None)
x3 = [o for o in right_side if abs(o["ratio_right_over_left"] - 3) < 1e-6]
res = {"n_seeds": len(seeds), "arms": out, "balance_point_right": bp_right, "balance_point_left": bp_left,
       "pass": bool(bp_right is not None and bp_left is not None and bp_right <= 2),
       "against_still_left_at_right_x3": bool(x3 and x3[0]["turn_signal"] > 0)}
print(f"{'arm':16s} {'R/L':>5s} {'signal':>7s} {'SE':>5s} {'turns':>7s} {'DNa02 L/R':>10s} {'CB0683 L/R':>11s} {'relay L/R':>10s}")
for o in out:
    print(f"{o['arm']:16s} {o['ratio_right_over_left']:5.2f} {o['turn_signal']:7.2f} {o['se']:5.2f} {o['turns']:>7s} "
          f"{o['DNa02_L']:4.1f}/{o['DNa02_R']:4.1f} {o['CB0683_L']:5.1f}/{o['CB0683_R']:5.1f} {o['relay_L']:5.0f}/{o['relay_R']:4.0f}")
print({k: v for k, v in res.items() if k != "arms"})
(root / "summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
