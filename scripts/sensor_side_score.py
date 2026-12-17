#!/usr/bin/env python3
"""Score docs/tracks/sensor-side-PLAN.md from runs/sensor-side/R0..R4.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/sensor_side_score.py
"""
import json
from pathlib import Path

import numpy as np

from fly_reembodiment.brain import malecns

ROOT = Path("runs/sensor-side")
DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
TYPES = ("HRN_VP5", "HRN_VP1d", "TRN_VP1m", "TRN_VP2")
NAMES = {"R0": "unchanged", "R1": "right sensors off", "R2": "left sensors off",
         "R3": "both sides' sensors off", "R4": "all idle sense cells off"}


def load(name):
    rows = json.loads((ROOT / name / "trials.json").read_text(encoding="utf-8"))["rows"]
    seeds = sorted({r["seed"] for r in rows})
    by = {(r["seed"], r["arm"]): r for r in rows}
    z = np.load(ROOT / name / "all_counts.npz")
    idx = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
    return seeds, by, z["counts"], z["neuron_ids"].astype(str), idx


def ms(x):
    return float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))


table = malecns.annotations(DATASET)
res, base = {}, None
for name in NAMES:
    if not (ROOT / name / "trials.json").exists():
        continue
    seeds, by, counts, ids, idx = load(name)
    col = lambda arm, k: np.array([by[(s, arm)][k] for s in seeds], float)
    d = lambda arm: col(arm, "DNa02_left") - col(arm, "DNa02_right")
    lean = d("both") - d("none")
    # input check: spikes of the four types per side, and smell receptors per side
    side = table.side.reindex(ids).to_numpy(object)
    kind = table.type.reindex(ids).fillna("").to_numpy(object)
    sens = np.isin(kind, TYPES)
    rows_both = [idx[(s, "both")] for s in seeds]
    sensor = {sd: float(counts[rows_both][:, sens & (side == sd)].sum(1).mean()) for sd in ("left", "right")}
    rec = {sd: float(col("both", f"receptor_{sd}").mean()) for sd in ("left", "right")}
    o = dict(n=len(seeds), seeds=[seeds[0], seeds[-1]], lean=ms(lean), lean_values=lean.tolist(),
             DNa02_both=[float(col("both", "DNa02_left").mean()), float(col("both", "DNa02_right").mean())],
             left_only=[float(col("left", "DNa02_left").mean()), float(col("left", "DNa02_right").mean())],
             right_only=[float(col("right", "DNa02_left").mean()), float(col("right", "DNa02_right").mean())],
             sensor_spikes_both=sensor, receptor_spikes_both=rec)
    if base is None:
        base = (lean, o)
    else:
        bl, bo = base
        welch = float(np.sqrt(lean.var(ddof=1) / len(lean) + bl.var(ddof=1) / len(bl)))
        o["fall_vs_R0"] = [float(bl.mean() - lean.mean()), welch]
        o["DNa02_total_vs_R0"] = sum(o["DNa02_both"]) / sum(bo["DNa02_both"])
        o["receptors_within_2pct"] = all(abs(rec[s] / bo["receptor_spikes_both"][s] - 1) <= 0.02 for s in rec)
    res[name] = o
if all(k in res for k in ("R0", "R1", "R2")):
    r0, r1, r2 = res["R0"]["lean"][0], res["R1"], res["R2"]
    a = r1["lean"][0] < r0 / 3 and abs(r1["lean"][0]) <= 2 * r1["lean"][1]
    b = r1["DNa02_total_vs_R0"] >= 0.5
    c = not (r2["fall_vs_R0"][0] > 2 * r2["fall_vs_R0"][1])
    l1, l2 = np.array(r1["lean_values"]), np.array(r2["lean_values"])
    diff12 = [float(l2.mean() - l1.mean()), float(np.sqrt(l1.var(ddof=1) / len(l1) + l2.var(ddof=1) / len(l2)))]
    res["rules"] = dict(a=bool(a), b=bool(b), c=bool(c), pass_right_sensors=bool(a and b and c),
                        R2_minus_R1=diff12,
                        against_R2_as_low_as_R1=bool(abs(diff12[0]) <= 2 * diff12[1]),
                        against_R1_no_fall=bool(not r1["fall_vs_R0"][0] > 2 * r1["fall_vs_R0"][1]))
if all(k in res for k in ("R3", "R4")):
    l3, l4 = np.array(res["R3"]["lean_values"]), np.array(res["R4"]["lean_values"])
    res["R3_minus_R4"] = [float(l3.mean() - l4.mean()), float(np.sqrt(l3.var(ddof=1) / len(l3) + l4.var(ddof=1) / len(l4)))]
for k, o in res.items():
    if k.startswith("R") and isinstance(o, dict) and "lean" in o:
        print(f"{k} {NAMES[k]:26s} lean {o['lean'][0]:+.2f} +/- {o['lean'][1]:.2f}  fall {o.get('fall_vs_R0', '-')}  "
              f"DNa02 both {o['DNa02_both']}  L-only {o['left_only']}  R-only {o['right_only']}  "
              f"sensors L/R {o['sensor_spikes_both']['left']:.0f}/{o['sensor_spikes_both']['right']:.0f}  "
              f"receptors ok {o.get('receptors_within_2pct', '-')}")
print({k: v for k, v in res.items() if not k.startswith("R") or k == "R3_minus_R4"})
(ROOT / "summary.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
