#!/usr/bin/env python3
"""Judge runs/spont-closed once, with the rules in its PLAN.md (written before running)."""

import json
import re
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path("runs/spont-closed")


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
    first = [r for r in rows if r["food_index"] == 0]
    metrics = json.loads((folder / "metrics.json").read_text("utf-8"))
    return {
        "folder": folder.name,
        "smelling_windows": int(m.sum()),
        "link_r": round(link, 3),
        "toward_smell_share": round(toward, 3),
        "food1_eaten": any(e["food"] == 0 for e in metrics["found_events"]),
        "closest_food1_mm": round(min(r["distance_to_food_mm"] for r in first), 2),
    }


seeds = range(500, 508)
res = {c: {s: measure(run_folder(f"{c}{s}")) for s in seeds} for c in ("A", "B")}
a = np.array([res["A"][s]["link_r"] for s in seeds])
b = np.array([res["B"][s]["link_r"] for s in seeds])
ta = np.array([res["A"][s]["toward_smell_share"] for s in seeds])
tb = np.array([res["B"][s]["toward_smell_share"] for s in seeds])
ca = np.array([res["A"][s]["closest_food1_mm"] for s in seeds])
cb = np.array([res["B"][s]["closest_food1_mm"] for s in seeds])
out = {
    "runs": res,
    "primary": {
        "B_link_above_A_in": int((b > a).sum()),
        "B_mean_link_r": round(float(b.mean()), 3),
        "A_mean_link_r": round(float(a.mean()), 3),
        "met": bool((b > a).sum() >= 6 and b.mean() >= 0.10),
    },
    "secondary": {
        "toward_smell_mean_A_B": [round(float(np.nanmean(ta)), 3), round(float(np.nanmean(tb)), 3)],
        "toward_smell_wilcoxon_p": float(stats.wilcoxon(tb, ta).pvalue)
        if np.any(tb != ta)
        else None,
        "food1_eaten_A_B": [
            sum(res["A"][s]["food1_eaten"] for s in seeds),
            sum(res["B"][s]["food1_eaten"] for s in seeds),
        ],
        "closest_food1_median_A_B_mm": [
            round(float(np.median(ca)), 2),
            round(float(np.median(cb)), 2),
        ],
        "closest_wilcoxon_p": float(stats.wilcoxon(cb, ca).pvalue) if np.any(cb != ca) else None,
    },
}
print(json.dumps(out, indent=1))
(ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
