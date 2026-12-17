#!/usr/bin/env python3
"""Score the outside-audit ratio run (plan: docs/tracks/lean-symmetry-PLAN.md, arm 19).

    PYTHONPATH=src .venv/Scripts/python.exe scripts/lean_audit_ratio.py runs/outside-audit/s1-ratio-silentsens

Turn signal = (left DNa02 - right DNa02) in a smell arm minus the same in that seed's "none" arm.
Prints mean +/- SE over seeds for each arm of the given folder and, for the same seeds, of the
unchanged model recorded earlier in runs/low-balance/p1 and p2.
"""

import json
import sys
from pathlib import Path

import numpy as np

UNCHANGED = (Path("runs/low-balance/p1"), Path("runs/low-balance/p2"))
ORDER = ("both", "L0.044_R0.132", "L0.132_R0.044")


def signals(folder, seeds=None):
    rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
    by = {(r["seed"], r["arm"]): r for r in rows}
    have = sorted({r["seed"] for r in rows})
    seeds = have if seeds is None else [s for s in seeds if s in have]
    out = {}
    for arm in sorted({r["arm"] for r in rows} - {"none"}):
        if not all((s, arm) in by and (s, "none") in by for s in seeds):
            continue
        d = lambda s, a: by[(s, a)]["DNa02_left"] - by[(s, a)]["DNa02_right"]
        out[arm] = {
            "signal": np.array([d(s, arm) - d(s, "none") for s in seeds], dtype=float),
            "left": np.mean([by[(s, arm)]["DNa02_left"] for s in seeds]),
            "right": np.mean([by[(s, arm)]["DNa02_right"] for s in seeds]),
            "rec_left": np.mean([by[(s, arm)]["receptor_left"] for s in seeds]),
            "rec_right": np.mean([by[(s, arm)]["receptor_right"] for s in seeds]),
        }
    none = {"left": np.mean([by[(s, "none")]["DNa02_left"] for s in seeds]),
            "right": np.mean([by[(s, "none")]["DNa02_right"] for s in seeds])}
    return seeds, out, none


def show(title, seeds, out, none):
    print(f"\n== {title}  n={len(seeds)} seeds {seeds[0]}-{seeds[-1]}")
    print(f"  none            DNa02 L/R {none['left']:.2f} / {none['right']:.2f}")
    for arm in [a for a in ORDER if a in out] + [a for a in out if a not in ORDER]:
        x = out[arm]
        s = x["signal"]
        se = s.std(ddof=1) / np.sqrt(len(s))
        print(f"  {arm:15s} DNa02 L/R {x['left']:.2f} / {x['right']:.2f}   turn signal {s.mean():+.2f} +/- {se:.2f}"
              f" (SD {s.std(ddof=1):.2f}; {s.mean() / se if se else float('nan'):+.1f} SE)"
              f"   receptors L/R {x['rec_left']:.0f} / {x['rec_right']:.0f}")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    folder = Path(argv[0])
    seeds, out, none = signals(folder)
    show(f"{folder.name} (changed model)", seeds, out, none)
    merged, merged_none = {}, None
    for f in UNCHANGED:
        s2, o2, n2 = signals(f, seeds)
        merged.update({k: v for k, v in o2.items() if k not in merged})
        merged_none = merged_none or n2
    show("unchanged model, same seeds (runs/low-balance p1, p2)", seeds, merged, merged_none)
    print("\nPaired difference per seed (changed - unchanged turn signal):")
    for arm in ORDER:
        if arm in out and arm in merged:
            d = out[arm]["signal"] - merged[arm]["signal"]
            print(f"  {arm:15s} {d.mean():+.2f} +/- {d.std(ddof=1) / np.sqrt(len(d)):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
