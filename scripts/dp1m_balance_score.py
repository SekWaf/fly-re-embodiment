#!/usr/bin/env python3
"""Score docs/tracks/dp1m-balance-PLAN.md (Amendment 1) from runs/dp1m-test/{A,B,C,D,R}."""
import json
import sys
from pathlib import Path

import numpy as np

root = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/dp1m-test")
rng = np.random.default_rng(0)


def load(name):
    j = json.loads((root / name / "trials.json").read_text(encoding="utf-8"))
    rows, seeds = j["rows"], sorted({r["seed"] for r in j["rows"]})
    by = {(r["seed"], r["arm"]): r for r in rows}

    def a(arm, key):
        return np.array([by[(s, arm)][key] for s in seeds], float)

    return a, j


def se(x):
    return float(x.std(ddof=1) / np.sqrt(len(x)))


def ratio_ci(num, den):
    idx = rng.integers(0, len(num), (10_000, len(num)))
    r = num[idx].mean(1) / den[idx].mean(1)
    return float(num.mean() / den.mean()), [float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))]


def parts(a, sizes):
    lean = (a("both", "DNa02_left") - a("both", "DNa02_right")) - (a("none", "DNa02_left") - a("none", "DNa02_right"))
    lresp = a("left", "DNa02_left") - a("none", "DNa02_left")
    rresp = a("right", "DNa02_right") - a("none", "DNa02_right")
    cbl = a("left", "CB0683_left") - a("none", "CB0683_left")
    cbr = a("right", "CB0683_right") - a("none", "CB0683_right")
    dp = {s: ((a(s, f"receptor_DP1m_{s}") - a("none", f"receptor_DP1m_{s}")).mean() / sizes["receptor_DP1m"][s],
              a("none", f"receptor_DP1m_{s}").mean() / sizes["receptor_DP1m"][s]) for s in ("left", "right")}
    other = {f"{arm}_{s}": (a(arm, f"receptor_{s}") - a(arm, f"receptor_DP1m_{s}")).mean()
             for arm in ("none", "left", "right", "both") for s in ("left", "right")}
    dm1va2 = {f"{arm}_{s}": a(arm, f"receptor_DM1_VA2_{s}").mean()
              for arm in ("none", "left", "right", "both") for s in ("left", "right")}
    return dict(lean=lean, lresp=lresp, rresp=rresp, cbl=cbl, cbr=cbr, dp=dp, other=other, dm1va2=dm1va2)


A, jA = load("A")
pa = parts(A, jA["sizes"])
res = {"A": {"lean": [pa["lean"].mean(), se(pa["lean"])], "DNa02_R/L": ratio_ci(pa["rresp"], pa["lresp"]),
             "CB0683_R/L": ratio_ci(pa["cbr"], pa["cbl"]), "DP1m_evoked_rest_per_cell": pa["dp"],
             "CB0683_L_R": [pa["cbl"].mean(), pa["cbr"].mean()]}}
for name, scaled_side in (("B", "right"), ("C", "left"), ("D", None)):
    if not (root / name / "trials.json").exists():
        continue
    a, j = load(name)
    p = parts(a, j["sizes"])
    other = "left" if scaled_side == "right" else "right"
    input_ok = None
    if scaled_side:
        input_ok = bool(abs(p["dp"][scaled_side][0] / p["dp"][other][0] - 1) <= 0.15)
    others_ok = all(abs(p["other"][k] / pa["other"][k] - 1) <= 0.02 for k in pa["other"]) if name != "D" else None
    r_dn, ci_dn = ratio_ci(p["rresp"], p["lresp"])
    r_cb, ci_cb = ratio_ci(p["cbr"], p["cbl"])
    rule1 = abs(p["lean"].mean()) < 2 * se(p["lean"]) and abs(p["lean"].mean()) < abs(pa["lean"].mean()) / 3
    rule2 = all(0.7 <= r <= 1.4 and 0.6 <= ci[0] and ci[1] <= 1.6 for r, ci in ((r_dn, ci_dn), (r_cb, ci_cb)))
    res[name] = {"scale": j.get("scale_input"), "lean": [p["lean"].mean(), se(p["lean"])],
                 "DNa02_R/L": [r_dn, ci_dn], "CB0683_R/L": [r_cb, ci_cb],
                 "CB0683_L_R": [p["cbl"].mean(), p["cbr"].mean()],
                 "DP1m_evoked_rest_per_cell": p["dp"], "input_check_DP1m": input_ok,
                 "other_receptors_within_2pct_of_A": others_ok,
                 "DM1_VA2_receptors_vs_A": {k: p["dm1va2"][k] / pa["dm1va2"][k] for k in pa["dm1va2"]},
                 "rule1_lean_removed": bool(rule1), "rule2_mirror": bool(rule2),
                 "against_lean_above_2/3_A": bool(abs(p["lean"].mean()) > 2 / 3 * abs(pa["lean"].mean()))}
if (root / "R" / "trials.json").exists():
    R, _ = load("R")
    keys = [k for k in jA["rows"][0] if k not in ("level", "seed", "arm")]
    res["replicate_scaled_path_identical"] = all(
        np.array_equal(R(arm, k), A(arm, k)[:1]) for arm in ("none", "left", "right", "both") for k in keys)
print(json.dumps(res, indent=1, default=float))
(root / "summary.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
