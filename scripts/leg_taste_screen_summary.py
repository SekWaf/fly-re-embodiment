#!/usr/bin/env python3
"""Judge runs/leg-taste-screen once (rules in its PLAN.md) and list descending-neuron changes."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("runs/leg-taste-screen")
TABLE = Path.home() / ".cache/fly-reembodiment/data/flywire_annotations.tsv"


def load(cond):
    rep = json.loads((ROOT / cond / "report.json").read_text("utf-8"))
    z = np.load(ROOT / cond / "counts.npz")
    rates = z["counts"] / rep["duration_s"]
    return (
        rep,
        z["ids"],
        {(t["seed"], t["source"]): r for t, r in zip(rep["trials"], rates, strict=True)},
    )


rep, ids, orig = load("original")
_, _, shuf = load("shuffled")
pos = {int(x): i for i, x in enumerate(ids)}
mn9 = np.array([pos[int(x)] for x in rep["mn9"]])
seeds = sorted({s for s, _ in orig})
sources = [s for s in dict.fromkeys(src for _, src in orig) if s != "baseline"]
t = pd.read_csv(TABLE, sep="\t", dtype=str, usecols=["root_id", "super_class", "cell_type"])
t = t.drop_duplicates("root_id").set_index("root_id")
dn = t[t.super_class == "descending"].reindex([str(x) for x in ids])
dn_types = {
    ty: np.array([pos[int(r)] for r in g.index]) for ty, g in dn.dropna().groupby("cell_type")
}
out = {"seeds": seeds, "rate_hz": rep["rate_hz"], "types": {}}
for src in sources:
    rise = [float(orig[(s, src)][mn9].mean() - orig[(s, "baseline")][mn9].mean()) for s in seeds]
    srise = [float(shuf[(s, src)][mn9].mean() - shuf[(s, "baseline")][mn9].mean()) for s in seeds]
    dchange = {
        ty: float(
            np.mean([orig[(s, src)][ix].mean() - orig[(s, "baseline")][ix].mean() for s in seeds])
        )
        for ty, ix in dn_types.items()
    }
    top = sorted(dchange.items(), key=lambda kv: -abs(kv[1]))[:6]
    out["types"][src] = {
        "mn9_rise_hz": [round(x, 2) for x in rise],
        "mn9_rise_shuffled_hz": [round(x, 2) for x in srise],
        "reaches_mn9": bool(min(rise) >= 5 and max(srise) < 0.5 * min(rise)),
        "top_dn_changes_hz": [[ty, round(v, 1)] for ty, v in top],
    }
print(json.dumps(out, indent=1))
(ROOT / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
