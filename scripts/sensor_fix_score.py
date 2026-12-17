#!/usr/bin/env python3
"""Score Amendment 1 of docs/tracks/sensor-side-PLAN.md: runs/sensor-fix/N0 (changed default, 0.17)
against runs/sensor-side/R0 (old default) and R3 (four sensor types silenced); N1 (0.044) descriptive."""
import json
from pathlib import Path

import numpy as np

from fly_reembodiment.brain import malecns

DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
PREFIXES = ("HRN_", "TRN_")
table = malecns.annotations(DATASET)


def load(folder):
    folder = Path(folder)
    rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
    seeds = sorted({r["seed"] for r in rows})
    by = {(r["seed"], r["arm"]): r for r in rows}
    z = np.load(folder / "all_counts.npz")
    idx = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
    col = lambda arm, k: np.array([by[(s, arm)][k] for s in seeds], float)
    d = lambda arm: col(arm, "DNa02_left") - col(arm, "DNa02_right")
    ids = z["neuron_ids"].astype(str)
    kind = table.type.reindex(ids).fillna("").to_numpy(object)
    side = table.side.reindex(ids).to_numpy(object)
    sens = np.array([k.startswith(PREFIXES) for k in kind])
    none_rows = [idx[(s, "none")] for s in seeds]
    hz = {sd: float(z["counts"][none_rows][:, sens & (side == sd)].mean() / 2.0) for sd in ("left", "right")}
    return dict(seeds=seeds, lean=d("both") - d("none"), col=col, sensor_hz_none=hz)


def ms(x):
    return round(float(x.mean()), 2), round(float(x.std(ddof=1) / np.sqrt(len(x))), 2)


def welch(a, b):
    return round(float(a.mean() - b.mean()), 2), round(float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))), 2)


res = {}
r0, r3, n0 = load("runs/sensor-side/R0"), load("runs/sensor-side/R3"), load("runs/sensor-fix/N0")
assert r0["seeds"] == n0["seeds"] == r3["seeds"]
rec = {k: {sd: float(v["col"]("both", f"receptor_{sd}").mean()) for sd in ("left", "right")} for k, v in (("R0", r0), ("N0", n0))}
for k, v in (("R0 old default", r0), ("R3 sensors silenced", r3), ("N0 new default", n0)):
    c = v["col"]
    res[k] = dict(lean=ms(v["lean"]), sensor_hz_none=v["sensor_hz_none"],
                  DNa02_both=[float(c("both", "DNa02_left").mean()), float(c("both", "DNa02_right").mean())],
                  left_only=[float(c("left", "DNa02_left").mean()), float(c("left", "DNa02_right").mean())],
                  right_only=[float(c("right", "DNa02_left").mean()), float(c("right", "DNa02_right").mean())])
n0_r3, n0_r0 = welch(n0["lean"], r3["lean"]), welch(n0["lean"], r0["lean"])
res["N0_minus_R3"], res["N0_minus_R0"] = n0_r3, n0_r0
res["pass"] = dict(
    i_sensors_quiet=all(h < 1 for h in n0["sensor_hz_none"].values()),
    ii_like_silenced=bool(abs(n0_r3[0]) <= 2 * n0_r3[1] and n0["lean"].mean() < r0["lean"].mean() / 3),
    iii_receptors_within_2pct=all(abs(rec["N0"][s] / rec["R0"][s] - 1) <= 0.02 for s in ("left", "right")))
if Path("runs/sensor-fix/N1/trials.json").exists():
    n1 = load("runs/sensor-fix/N1")
    c = n1["col"]
    res["N1 new default, weak smell (descriptive)"] = dict(
        lean=ms(n1["lean"]), sensor_hz_none=n1["sensor_hz_none"],
        DNa02_both=[float(c("both", "DNa02_left").mean()), float(c("both", "DNa02_right").mean())],
        left_only=[float(c("left", "DNa02_left").mean()), float(c("left", "DNa02_right").mean())],
        right_only=[float(c("right", "DNa02_left").mean()), float(c("right", "DNa02_right").mean())])
print(json.dumps(res, indent=1))
Path("runs/sensor-fix/summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
