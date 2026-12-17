"""Observation: at which synaptic distance from the left E wind cells does the response to E_left (on left-side cells)
stop matching the response to mirrored E_right (on right-side cells)? Hop = shortest path (any edge with |w| >= 5) from
the left E cells. Per bilateral type and hop: ipsi_EL (L cells) vs ipsi_ER (R cells) from mirror_break.csv."""
import sys
import numpy as np
import pandas as pd
import scipy.sparse as sp
sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402

table, pre, post, w = model_graph()
kind = table.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(table)])
n = len(table)
strong = np.abs(w) >= 5
A = sp.csr_matrix((np.ones(strong.sum()), (pre[strong], post[strong])), shape=(n, n))
src = np.flatnonzero(np.char.startswith(kind.astype(str), "JO-E") & (side == "L"))
dist = np.full(n, np.inf); dist[src] = 0
front = np.zeros(n, bool); front[src] = True
for h in range(1, 8):
    reach = (A.T @ front.astype(float)) > 0
    new = reach & ~np.isfinite(dist)
    dist[new] = h; front = new
    if not new.any(): break
t = pd.DataFrame({"type": kind, "side": side, "hop": dist})
hop = t[(t.side == "L") & np.isfinite(t.hop)].groupby("type").hop.min()
g = pd.read_csv("runs/walkmode-mirror/mirror_break.csv", index_col=0)
g["hop"] = hop.reindex(g.index)
g = g[np.isfinite(g.hop)]
g["big"] = g[["ipsi_EL(L cells)", "ipsi_ER(R cells)"]].abs().max(1)
rows = []
for h, sub in g.groupby("hop"):
    s = sub[sub.big >= 20]
    if len(s) < 3: continue
    a, b = s["ipsi_EL(L cells)"], s["ipsi_ER(R cells)"]
    rows.append({"hop": int(h), "types": len(s), "corr L vs R": round(float(np.corrcoef(a, b)[0, 1]), 2),
                 "median |gap|/max": round(float((np.abs(a - b) / s.big).median()), 2),
                 "sum L": round(float(a.sum())), "sum R": round(float(b.sum()))})
print(pd.DataFrame(rows).to_string(index=False))
show = ["PS059", "DNa02", "DNg29", "DNb06", "ExR4", "GLNO", "DNp21", "AMMC003", "AMMC004", "CB0986", "WEDPN16_d", "PS019", "PS137", "LAL084", "LAL074"]
print(g.reindex([s for s in show if s in g.index])[["hop", "ipsi_EL(L cells)", "ipsi_ER(R cells)", "contra_EL(R cells)", "contra_ER(L cells)"]].round(0).to_string())
