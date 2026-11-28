#!/usr/bin/env python3
"""Judge runs/al-depression once, with the rules written in its PLAN.md before running."""

import json
from pathlib import Path

import numpy as np

ROOT = Path("runs/al-depression")


def judge(cond: str) -> dict:
    rep = json.loads((ROOT / cond / "report.json").read_text("utf-8"))
    by = {}
    for r in rep["results"]:
        by.setdefault(r["trial"], []).append(r["rates_hz"])

    def mean(trial, group):
        return float(np.mean([r[group] for r in by[trial]]))

    def rise(trial, group):
        return mean(trial, group) - mean("baseline", group)

    dm1 = lambda trial: (rise(trial, "DM1_PN_L") + rise(trial, "DM1_PN_R")) / 2
    steps = [dm1(f"dm1_{r}") for r in (10, 25, 50, 100)]
    rest = {
        g: round(mean("baseline", g), 1) for g in ("DM1_PN_L", "DM1_PN_R", "VA2_PN_L", "VA2_PN_R")
    }
    va2 = (rise("dm1_100", "VA2_PN_L") + rise("dm1_100", "VA2_PN_R")) / 2
    side = {}
    for stim, ipsi, contra in (("antenna_left", "L", "R"), ("antenna_right", "R", "L")):
        a, b = rise(stim, f"vinegar_PN_{ipsi}"), rise(stim, f"vinegar_PN_{contra}")
        side[stim] = {
            "ipsi_rise_hz": round(a, 1),
            "contra_rise_hz": round(b, 1),
            "ipsi_over_contra": round(a / b, 2) if b > 0 else None,
            "DNa01_L_minus_R": round(mean(stim, "DNa01_L") - mean(stim, "DNa01_R"), 1),
            "DNa02_L_minus_R": round(mean(stim, "DNa02_L") - mean(stim, "DNa02_R"), 1),
        }
    rules = {
        "1_resting_pns_le_10hz": all(v <= 10 for v in rest.values()),
        "2_graded": bool(all(np.diff(steps) > 0) and steps[3] - steps[1] >= 30),
        "3_channel_specific": bool(va2 <= 10),
        "4_sided": all(
            s["ipsi_rise_hz"] > 0 and s["ipsi_rise_hz"] >= 1.2 * max(s["contra_rise_hz"], 0)
            for s in side.values()
        ),
    }
    return {
        "depression": rep["depression"],
        "variant": rep["variant"],
        "resting_pn_hz": rest,
        "dm1_pn_rise_hz_at_10_25_50_100": [round(x, 1) for x in steps],
        "va2_rise_with_dm1_100_hz": round(va2, 1),
        "one_antenna": side,
        "rules": rules,
        "realistic_relay": all(rules.values()),
    }


out = {c: judge(c) for c in ("C0", "C1", "C2") if (ROOT / c / "report.json").exists()}
print(json.dumps(out, indent=1))
(ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
