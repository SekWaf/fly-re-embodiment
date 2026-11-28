#!/usr/bin/env python3
"""Judge runs/spont-confirm once, with the rules in its PLAN.md (written before running)."""

import json
import re
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path("runs/spont-confirm")
SEEDS = range(600, 616)


def run_folder(name: str) -> Path:
    text = (ROOT / "logs" / f"{name}.log").read_text("utf-8", errors="replace")
    match = re.search(r'"event": "computing", "output": "([^"]+)"', text)
    return Path(match.group(1).replace("\\\\", "\\"))


def measure(folder: Path) -> dict:
    rows = [json.loads(x) for x in (folder / "trace.jsonl").open()]
    odor = np.array([r["odor"] for r in rows])
    eat = np.array([r["eating"] for r in rows])
    smell = np.array([r["stimulus_rate_hz"] for r in rows])
    steer = np.array([r["steer_hz"] for r in rows])
    dec = np.array([r["decided_drive"] for r in rows])
    m = ~eat & (odor.mean(1) > 1e-3)
    x, y = smell[m, 0] - smell[m, 1], steer[m, 0] - steer[m, 1]
    link = float(np.corrcoef(x, y)[0, 1]) if m.sum() > 2 and x.std() > 0 and y.std() > 0 else 0.0
    turn = dec[m, 1] - dec[m, 0]  # + turns left
    use = (turn != 0) & (x != 0)
    toward = float(np.mean(np.sign(turn[use]) == np.sign(x[use]))) if use.any() else float("nan")
    first = [r for r in rows if r["food_index"] == 0 and not r["eating"]]
    err = []
    for r in first:
        p, f = r["position_mm"], r["food_mm"]
        want = np.arctan2(f[1] - p[1], f[0] - p[0])
        err.append(abs((want - r["yaw_rad"] + np.pi) % (2 * np.pi) - np.pi))
    in_smell = float(np.mean([np.mean(r["odor"]) > 1e-3 for r in first]))
    metrics = json.loads((folder / "metrics.json").read_text("utf-8"))
    return {
        "folder": folder.name,
        "smelling_windows": int(m.sum()),
        "link_r": round(link, 3),
        "toward_smell_share": round(toward, 3),
        "food1_eaten": any(e["food"] == 0 for e in metrics["found_events"]),
        "closest_food1_mm": round(
            min(r["distance_to_food_mm"] for r in rows if r["food_index"] == 0), 2
        ),
        "pointing_error_deg": round(float(np.degrees(np.mean(err))), 1),
        "in_smell_share": round(in_smell, 3),
    }


res = {c: {s: measure(run_folder(f"{c}{s}")) for s in SEEDS} for c in ("A", "B")}


def col(c, k):
    return np.array([res[c][s][k] for s in SEEDS], dtype=float)


ea, eb = int(col("A", "food1_eaten").sum()), int(col("B", "food1_eaten").sum())
n = len(SEEDS)
fisher_p = float(stats.fisher_exact([[eb, n - eb], [ea, n - ea]], alternative="greater").pvalue)
pa, pb = col("A", "pointing_error_deg"), col("B", "pointing_error_deg")
la, lb = col("A", "link_r"), col("B", "link_r")
ta, tb = col("A", "toward_smell_share"), col("B", "toward_smell_share")
out = {
    "runs": res,
    "primary": {
        "food1_eaten_A_B": [ea, eb],
        "fisher_one_sided_p": round(fisher_p, 4),
        "met": bool(eb > ea and fisher_p < 0.05),
    },
    "secondary": {
        "pointing_error_mean_A_B_deg": [round(float(pa.mean()), 1), round(float(pb.mean()), 1)],
        "pointing_wilcoxon_p_B_less": float(stats.wilcoxon(pb, pa, alternative="less").pvalue)
        if np.any(pb != pa)
        else None,
        "link_r_mean_A_B": [round(float(la.mean()), 3), round(float(lb.mean()), 3)],
        "B_link_above_A_in": int((lb > la).sum()),
        "toward_smell_mean_A_B": [round(float(np.nanmean(ta)), 3), round(float(np.nanmean(tb)), 3)],
        "stay_in_smell_95_A_B": [
            int((col("A", "in_smell_share") >= 0.95).sum()),
            int((col("B", "in_smell_share") >= 0.95).sum()),
        ],
    },
}
print(json.dumps(out, indent=1))
(ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
