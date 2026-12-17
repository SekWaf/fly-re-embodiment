#!/usr/bin/env python3
"""Score docs/tracks/mirrored-cb0683-PLAN.md from runs/mirror-cb0683/{baseline,mirrored}."""
import json
import sys
from pathlib import Path

import numpy as np


def load(folder):
    rows = json.loads((Path(folder) / "trials.json").read_text(encoding="utf-8"))["rows"]
    seeds = sorted({r["seed"] for r in rows})

    def arr(arm, key):
        by = {r["seed"]: r for r in rows if r["arm"] == arm}
        return np.array([by[s][key] for s in seeds], dtype=float)

    return arr


def se(x):
    return float(x.std(ddof=1) / np.sqrt(len(x)))


root = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/mirror-cb0683")
b, m = load(root / "baseline"), load(root / "mirrored")


def parts(a):
    lean = (a("both", "DNa02_left") - a("both", "DNa02_right")) - (
        a("none", "DNa02_left") - a("none", "DNa02_right"))
    lresp = a("left", "DNa02_left") - a("none", "DNa02_left")
    rresp = a("right", "DNa02_right") - a("none", "DNa02_right")
    relay = {f"{arm}_{side}": a(arm, f"relay_DM1_VA2_{side}").mean()
             for arm in ("none", "left", "right", "both") for side in ("left", "right")}
    both = (a("both", "DNa02_left").mean(), a("both", "DNa02_right").mean())
    return lean, lresp, rresp, relay, both


bl, bL, bR, brelay, bboth = parts(b)
ml, mL, mR, mrelay, mboth = parts(m)
r1 = all(abs(mrelay[k] / brelay[k] - 1) <= 0.2 for k in mrelay if brelay[k] > 0)
r2 = mR.mean() >= 0.5 * mL.mean() and mR.mean() > 2 * se(mR)
welch_lean = se(ml)
r3 = abs(ml.mean()) < 2 * welch_lean or abs(ml.mean()) < abs(bl.mean()) / 3
r4 = abs(mL.mean() / bL.mean() - 1) <= 0.3 if bL.mean() else False
res = {
    "baseline": {"lean": [bl.mean(), se(bl)], "left_only_left": [bL.mean(), se(bL)],
                 "right_only_right": [bR.mean(), se(bR)], "both_left_right": bboth},
    "mirrored": {"lean": [ml.mean(), se(ml)], "left_only_left": [mL.mean(), se(mL)],
                 "right_only_right": [mR.mean(), se(mR)], "both_left_right": mboth},
    "relay_ratio": {k: mrelay[k] / brelay[k] for k in mrelay if brelay[k] > 0},
    "rule1_input_arrives": bool(r1), "rule2_mirror": bool(r2),
    "rule3_no_left_lean": bool(r3), "rule4_left_unchanged": bool(r4),
}
print(json.dumps(res, indent=1, default=float))
(root / "summary.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
