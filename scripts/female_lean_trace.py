"""Observation (no new runs): where does the female map's resting left lean appear? Uses saved 'none' arm counts."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain.antennal_lobe import load_annotations, load_rows

DATA = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
RUN = Path("runs/flywire-sides/level-0.044")
z = np.load(RUN / "all_counts.npz")
rows = json.loads((RUN / "trials.json").read_text())["rows"]
none = [i for i, r in enumerate(rows) if r["arm"] == "none"]
counts = z["counts"][none].astype(float)          # (16, n)
ids = z["neuron_ids"].astype(str)
ann = load_annotations(DATA).reindex(ids)
mean = counts.mean(0)
df = pd.DataFrame({"id": ids, "type": ann.cell_type.fillna("").values, "side": ann.side.fillna("na").values,
                   "spk": mean})
print("cells firing >0 in none arm:", (mean > 0).sum(), "of", len(ids))
g = df[df.side.isin(["left", "right"]) & (df.type != "")].groupby(["type", "side"]).spk.sum().unstack(fill_value=0)
g["diff"] = g["left"] - g["right"]; g["tot"] = g["left"] + g["right"]
g["idx"] = g["diff"] / g["tot"].replace(0, np.nan)
act = g[g.tot >= 20].sort_values("diff", key=abs, ascending=False)
if len(sys.argv) < 2: print(act.head(40).round(1).to_string())
act.to_csv("runs/female-lean/type_lr_none.csv")
# inputs per side, weighted by presynaptic activity, walked upstream from DNa02
conn = load_rows(DATA)
pos = pd.Series(np.arange(len(ids)), index=ids)
conn = conn[conn.pre.isin(pos.index) & conn.post.isin(pos.index)]
conn["pre_spk"] = mean[pos[conn.pre].to_numpy()]
conn["drive"] = conn.pre_spk * conn.synapses * np.where(conn.excitatory, 1, -1)
conn["pre_type"] = df.type.to_numpy()[pos[conn.pre].to_numpy()]
conn["pre_side"] = df.side.to_numpy()[pos[conn.pre].to_numpy()]
conn["post_type"] = df.type.to_numpy()[pos[conn.post].to_numpy()]
conn["post_side"] = df.side.to_numpy()[pos[conn.post].to_numpy()]


def inputs(target, k=8):
    out = {}
    for side in ("left", "right"):
        sub = conn[(conn.post_type == target) & (conn.post_side == side)]
        out[side] = sub.groupby(["pre_type", "pre_side"]).drive.sum()
        print(f"  {target} {side}: spikes {g.loc[target, side] if target in g.index else 0:.1f}; net input drive {sub.drive.sum():.0f}")
    both = pd.concat(out, axis=1).fillna(0)
    both["L_minus_R"] = both["left"] - both["right"]
    top = both.reindex(both.L_minus_R.abs().sort_values(ascending=False).index).head(k)
    print(top.round(0).to_string())
    return top


import sys
for t in (sys.argv[1:] or ["DNa02", "DNae005"]):
    print(f"\n== inputs to {t} (drive = presyn spikes x synapses x sign; left vs right target cell)")
    inputs(t)
