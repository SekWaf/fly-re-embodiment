#!/usr/bin/env python3
"""Judge the looming test once, by the rules in runs/vision/PLAN.md, and write summary.json.

PYTHONPATH=src .venv/Scripts/python.exe scripts/vision_loom_summary.py runs/vision
"""

import json
import sys
from pathlib import Path

import numpy as np

PRE, STIM, POST = 15, 25, 5
STEP_S = 0.02


def load(folder: Path):
    report = json.loads((folder / "report.json").read_text("utf-8"))
    counts = np.load(folder / "counts.npz")["counts"]  # (trials, steps, groups)
    return report, counts


def table(report, counts):
    names = report["groups"]
    gf = [names.index("DNp01_L"), names.index("DNp01_R")]
    out = {}
    for k, trial in enumerate(report["trials"]):
        c = counts[k]
        out.setdefault(trial["stimulus"], {})[trial["seed"]] = {
            "gf_response": int(c[PRE:, gf].sum()),
            "gf_baseline_hz": float(c[5:PRE, gf].sum() / (10 * STEP_S)),
            "by_group_hz": {
                g: float(
                    c[PRE:, i].sum() / ((STIM + POST) * STEP_S * max(report["group_sizes"][g], 1))
                )
                for i, g in enumerate(names)
            },
        }
    return out


def main() -> int:
    root = Path(sys.argv[1])
    summary, tables = {}, {}
    for cond in ("original", "shuffled", "silenced"):
        if (root / cond / "report.json").exists():
            tables[cond] = table(*load(root / cond))
    o = tables["original"]
    seeds = sorted(o["loom"])
    n = len(seeds)
    loom = np.array([o["loom"][s]["gf_response"] for s in seeds])
    static = np.array([o["static"][s]["gf_response"] for s in seeds])
    recede = np.array([o["recede"][s]["gf_response"] for s in seeds])
    base = np.mean([o["loom"][s]["gf_baseline_hz"] for s in seeds])
    base_all = np.mean([v["gf_baseline_hz"] for st in o.values() for v in st.values()])
    rules = {
        "R0_quiet_grey": bool(base_all < 1.0),
        "R1_fires": int((loom >= 1).sum()) >= 6,
        "R2_selective": bool(
            (loom > static).sum() >= 6
            and (loom > recede).sum() >= 6
            and loom.mean() >= 2 * max(static.mean(), recede.mean())
            and loom.mean() > 0
        ),
        "R3_above_baseline": bool(loom.mean() / (0.6) >= max(2 * base, 1.0)),
    }
    for key, cond, frac in (("R4a_shuffled", "shuffled", 0.5), ("R4b_silenced", "silenced", 0.25)):
        if cond in tables:
            m = np.mean([v["gf_response"] for v in tables[cond]["loom"].values()])
            rules[key] = bool(m <= frac * loom.mean())
            summary[f"{cond}_loom_mean"] = float(m)
        else:
            rules[key] = None
    summary.update(
        n_seeds=n,
        loom_counts=loom.tolist(),
        static_counts=static.tolist(),
        recede_counts=recede.tolist(),
        loom_mean=float(loom.mean()),
        static_mean=float(static.mean()),
        recede_mean=float(recede.mean()),
        baseline_hz=float(base),
        rules=rules,
        passed=all(v is True for v in rules.values()),
    )
    # where the signal is, in mean Hz over the response window (original, loom vs static vs recede)
    groups = list(o["loom"][seeds[0]]["by_group_hz"])
    summary["group_rates_hz"] = {
        stim: {g: float(np.mean([o[stim][s]["by_group_hz"][g] for s in seeds])) for g in groups}
        for stim in ("loom", "static", "recede")
    }
    for cond in ("shuffled", "silenced"):
        if cond in tables:
            summary[f"{cond}_counts"] = {
                stim: [v["gf_response"] for v in tables[cond][stim].values()]
                for stim in tables[cond]
            }
    (root / "summary.json").write_text(json.dumps(summary, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "group_rates_hz"}, indent=1))
    for g in ("LPLC2_L", "LPLC2_R", "LC4_L", "LC4_R", "DNp01_L", "DNp01_R"):
        print(
            g, {s: round(summary["group_rates_hz"][s][g], 2) for s in ("loom", "static", "recede")}
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
