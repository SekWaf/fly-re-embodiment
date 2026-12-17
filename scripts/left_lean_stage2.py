#!/usr/bin/env python3
"""Stage 2 scoring of docs/tracks/left-lean-trace-PLAN.md (Amendment 2).

    .venv/Scripts/python.exe scripts/left_lean_stage2.py runs/left-lean/stage2 --control TYPE
Each subfolder holds one trials.json; the one with no switched-off types is the baseline.
"""

import argparse
import json
from pathlib import Path

import numpy as np


def load(folder):
    d = json.loads((folder / "trials.json").read_text(encoding="utf-8"))
    rows = [r for r in d["rows"] if r["level"] == 0.17]
    seeds = sorted({r["seed"] for r in rows})

    def arr(arm, key):
        by = {r["seed"]: r for r in rows if r["arm"] == arm}
        return np.array([by[s][key] for s in seeds], dtype=float)

    lean = (arr("both", "DNa02_left") - arr("both", "DNa02_right")) - (
        arr("none", "DNa02_left") - arr("none", "DNa02_right"))
    return {
        "types": d.get("silenced_types", []),
        "cells": d.get("silenced_cells", 0),
        "lean": lean,
        "both_left": arr("both", "DNa02_left"),
        "both_right": arr("both", "DNa02_right"),
        "relay": arr("both", "relay_DM1_VA2_left") + arr("both", "relay_DM1_VA2_right"),
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--control", required=True)
    a = p.parse_args(argv)
    runs = [load(f.parent) for f in sorted(a.folder.rglob("trials.json"))]
    base = next(r for r in runs if not r["types"])
    b_total = base["both_left"].mean() + base["both_right"].mean()
    b_share = base["both_left"].mean() / b_total if b_total else float("nan")
    print(f"baseline: lean {base['lean'].mean():.2f} (SE {base['lean'].std(ddof=1)/4:.2f}); "
          f"DNa02 both L/R {base['both_left'].mean():.2f}/{base['both_right'].mean():.2f}; "
          f"relay {base['relay'].mean():.0f}")
    results = {}
    for r in runs:
        if r is base:
            continue
        name = "+".join(r["types"])
        fall = base["lean"].mean() - r["lean"].mean()
        welch = np.sqrt(base["lean"].var(ddof=1) / len(base["lean"]) + r["lean"].var(ddof=1) / len(r["lean"]))
        total = r["both_left"].mean() + r["both_right"].mean()
        share = r["both_left"].mean() / total if total else float("nan")
        c1 = fall >= 0.5 * base["lean"].mean() and fall > 2 * welch
        c2 = total >= 0.5 * b_total and abs(share - 0.5) < abs(b_share - 0.5)
        c3 = abs(r["relay"].mean() / base["relay"].mean() - 1) <= 0.2
        results[name] = {
            "cells_off": r["cells"], "lean": float(r["lean"].mean()), "fall": float(fall),
            "welch_se": float(welch), "DNa02_both_left": float(r["both_left"].mean()),
            "DNa02_both_right": float(r["both_right"].mean()), "left_share": float(share),
            "relay_ratio": float(r["relay"].mean() / base["relay"].mean()),
            "rule1_halved": bool(c1), "rule2_response_kept": bool(c2), "rule3_smell_arrives": bool(c3),
        }
    control_ok = not results.get(a.control, {}).get("rule1_halved", True) if a.control in results else None
    for name, v in results.items():
        v["rule4_control_clean"] = control_ok
        v["carries_lean"] = bool(name != a.control and v["rule1_halved"] and v["rule2_response_kept"]
                                 and v["rule3_smell_arrives"] and control_ok)
        print(name, json.dumps({k: (round(x, 2) if isinstance(x, float) else x) for k, x in v.items()}))
    (a.folder / "stage2-summary.json").write_text(json.dumps(
        {"baseline": {"lean": float(base["lean"].mean()), "both_left": float(base["both_left"].mean()),
                      "both_right": float(base["both_right"].mean())}, "control": a.control,
         "results": results}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
