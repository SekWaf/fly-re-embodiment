#!/usr/bin/env python3
"""Score the still-fly smell sides test against its plan (Amendment 1) and draw one picture.

    .venv/Scripts/python.exe scripts/still_fly_smell_sides_summary.py runs/still-fly-sides
(reads every trials.json under the folder)
"""

import json
import sys
from pathlib import Path

import numpy as np

DNA02_W, DNA01_W = 4.0, 1.0  # motor.py DNA02_GAIN, DNA01_GAIN


def main(argv=None) -> int:
    out = Path((argv or sys.argv[1:])[0])
    rows, sizes, duration, replicate = [], None, None, []
    for f in sorted(out.rglob("trials.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        rows += d["rows"]
        sizes, duration = d["sizes"], d["duration_s"]
        replicate.append(bool(d.get("replicate_identical")))
    for r in rows:
        for side in ("left", "right"):
            r[f"DNa01_{side}"] = r[f"turn_{side}"] - r[f"DNa02_{side}"]
            r[f"weighted_{side}"] = DNA02_W * r[f"DNa02_{side}"] + DNA01_W * r[f"DNa01_{side}"]
    levels = sorted({r["level"] for r in rows})
    seeds = sorted({r["seed"] for r in rows})
    arms = ["none", "left", "right", "both"]

    def get(level, arm, key):
        by = {r["seed"]: r for r in rows if r["level"] == level and r["arm"] == arm}
        return np.array([by[s][key] for s in seeds], dtype=float)

    def signal(level, arm, key="weighted"):
        return get(level, arm, f"{key}_left") - get(level, arm, f"{key}_right")

    def se(x):
        return float(x.std(ddof=1) / np.sqrt(len(x)))

    report = {"sizes": sizes, "duration_s": duration, "seeds": seeds,
              "replicate_identical": replicate, "levels": {}}
    for level in levels:
        base = signal(level, "none")
        rel_l = signal(level, "left") - base
        rel_r = signal(level, "right") - base
        diff = rel_l - rel_r
        lrec = get(level, "left", "receptor_DM1_VA2_left") >= 2 * get(level, "left", "receptor_DM1_VA2_right")
        rrec = get(level, "right", "receptor_DM1_VA2_right") >= 2 * get(level, "right", "receptor_DM1_VA2_left")
        rule2 = (int((diff > 0).sum()) >= 12 and diff.mean() > 2 * se(diff)
                 and rel_l.mean() > 0 and rel_r.mean() < 0)
        rule3 = (np.sign(rel_l.mean()) == np.sign(rel_r.mean()) != 0
                 and abs(rel_l.mean()) > 2 * se(rel_l) and abs(rel_r.mean()) > 2 * se(rel_r))
        means = {
            arm: {k: [float(get(level, arm, f"{k}_{s}").mean()) for s in ("left", "right")]
                  for k in ("receptor_DM1_VA2", "relay_DM1_VA2", "DNa02", "DNa01", "walk")}
            for arm in arms
        }
        report["levels"][str(level)] = {
            "means_left_right": means,
            "rule1_input_arrives": bool(lrec.all() and rrec.all()),
            "rule1_seeds_ok": f"{int(lrec.sum())}/{len(seeds)} left, {int(rrec.sum())}/{len(seeds)} right",
            "baseline_weighted_signal_mean": float(base.mean()),
            "left_only_rel_mean_se": [float(rel_l.mean()), se(rel_l)],
            "right_only_rel_mean_se": [float(rel_r.mean()), se(rel_r)],
            "pairs_left_above_right": f"{int((diff > 0).sum())}/{len(seeds)}",
            "rule2_follows_side": bool(rule2),
            "rule3_fixed_bias": bool(rule3),
            "verdict": ("follows the smell side" if rule2 else
                        "fixed bias" if rule3 else "no clear side response at this level"),
            "unweighted_left_only_rel_mean": float((signal(level, "left", "turn") - signal(level, "none", "turn")).mean()),
            "unweighted_right_only_rel_mean": float((signal(level, "right", "turn") - signal(level, "none", "turn")).mean()),
        }
    (out / "summary.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "means_left_right"}
                      for k, v in report["levels"].items()}, indent=1))
    print("replicate identical:", replicate)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = {"none": "no smell", "left": "left antenna\nonly", "right": "right antenna\nonly",
             "both": "both\nantennae"}
    panels = [("receptor_DM1_VA2", "Vinegar smell receptors (spikes)"),
              ("relay_DM1_VA2", "Vinegar smell relay cells (spikes)"),
              ("DNa02", "Main turn cell DNa02 (spikes)")]
    fig, axes = plt.subplots(len(levels), 3, figsize=(13, 3.8 * len(levels)), squeeze=False)
    x = np.arange(len(arms))
    for i, level in enumerate(levels):
        for j, (key, title) in enumerate(panels):
            ax = axes[i][j]
            for k, (side, colour) in enumerate((("left", "#2a6fdb"), ("right", "#e0702a"))):
                vals = [get(level, a, f"{key}_{side}") for a in arms]
                ax.bar(x + (k - 0.5) * 0.38, [v.mean() for v in vals], 0.36,
                       yerr=[v.std(ddof=1) for v in vals], color=colour, capsize=3,
                       label=f"{side} side of the brain")
            ax.set_xticks(x, [names[a] for a in arms], fontsize=8)
            lab = "weak smell (typical)" if level < 0.1 else "strong smell (top 10%)"
            ax.set_title(f"{title}\n{lab}", fontsize=9)
            ax.spines[["top", "right"]].set_visible(False)
            if i == 0 and j == 0:
                ax.legend(fontsize=8, frameon=False)
    fig.suptitle(f"Fly held still, smell set at each antenna for {duration:g} s; "
                 f"{len(seeds)} repeats per bar (bar = average, line = spread)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "still-fly-smell-sides.png", dpi=130)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
