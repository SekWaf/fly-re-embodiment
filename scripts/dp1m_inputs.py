"""Post-hoc observation: inputs onto DP1m receptor cells per side, by sender type
(synapses per receptor cell, and evoked drive = signed synapses x evoked spikes, one-sided smell on the same side)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
from fly_reembodiment.brain import malecns as m
DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
folder = Path(sys.argv[1]); typ = sys.argv[2] if len(sys.argv) > 2 else "ORN_DP1m"
field = "type"
rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
z = np.load(folder / "all_counts.npz"); counts = z["counts"].astype(float); ids = z["neuron_ids"].astype(str)
seeds = sorted({r["seed"] for r in rows}); idx = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
arm = {a: counts[[idx[(s, a)] for s in seeds]].mean(0) for a in ("none", "left", "right")}
pos = pd.Series(np.arange(len(ids)), index=ids)
t = m.annotations(DATASET)
nt = pd.read_feather(m.checked_file(DATASET, m.TRANSMITTERS), columns=["body", "consensus_nt"])
sign = nt.assign(body=nt.body.astype(str)).set_index("body").consensus_nt.map(m.SIGNS)
w = pd.read_feather(m.checked_file(DATASET, m.CONNECTIONS))
res = {}
for sd in ("left", "right"):
    cells = [c for c in t.index[(t.type == typ) & (t.side == sd)] if c in pos.index]
    e = w[w.body_post.astype(str).isin(cells)].copy()
    e["pre"] = e.body_pre.astype(str)
    e = e[e.pre.isin(pos.index)]
    e["s"] = sign.reindex(e.pre).fillna(0).to_numpy()
    e["ptype"] = t.type.reindex(e.pre).fillna("?").to_numpy()
    e["pside"] = t.side.reindex(e.pre).fillna("?").to_numpy()
    ev = arm[sd] - arm["none"]
    e["drive"] = e.weight * e.s * ev[pos[e.pre].to_numpy()]
    e["restdrive"] = e.weight * e.s * arm["none"][pos[e.pre].to_numpy()]
    g = e.groupby(["ptype"]).agg(syn=("weight", "sum"), drive=("drive", "sum"), rest=("restdrive", "sum"))
    res[sd] = g / len(cells)
    print(f"{sd}: {len(cells)} cells, input synapses per cell {e.weight.sum()/len(cells):.0f}, "
          f"evoked drive/cell {e.drive.sum()/len(cells):.0f}, rest drive/cell {e.restdrive.sum()/len(cells):.0f}, "
          f"inputs from same side {e[e.pside==sd].weight.sum()/e.weight.sum():.2f}")
j = res["left"].join(res["right"], lsuffix="_L", rsuffix="_R", how="outer").fillna(0)
j["d"] = j.drive_L - j.drive_R
pd.set_option("display.width", 200)
print(j.reindex(j.d.abs().sort_values(ascending=False).index).head(15).round(1).to_string())
print("by synapses per cell:")
j["ds"] = j.syn_L - j.syn_R
print(j.reindex(j.ds.abs().sort_values(ascending=False).index).head(10).round(1).to_string())
