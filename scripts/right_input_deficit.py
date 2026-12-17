"""Observation (wiring only): total input (sum |model weight|) per cell type, right side / left side, for bilateral types
near the left E wind cells (hop <= 2, any edge |w| >= 5) vs all bilateral types in the brain. Same cell counts per
side only, so the ratio reflects tracing/wiring, not cell number."""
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
inp = np.bincount(post, weights=np.abs(w), minlength=n)
df = pd.DataFrame({"type": kind, "side": side, "inp": inp})
df = df[(df.type != "") & df.side.isin(["L", "R"]) & ~df.type.str.startswith("JO")]
cnt = df.groupby(["type", "side"]).size().unstack(fill_value=0)
tot = df.groupby(["type", "side"]).inp.sum().unstack(fill_value=0)
ok = (cnt.L == cnt.R) & (cnt.L > 0) & (tot.L + tot.R > 200)
ratio = np.log2((tot.R[ok] + 1) / (tot.L[ok] + 1))
strong = np.abs(w) >= 5
A = sp.csr_matrix((np.ones(strong.sum()), (pre[strong], post[strong])), shape=(n, n))
src = np.flatnonzero(np.char.startswith(kind.astype(str), "JO-E") & (side == "L"))
front = np.zeros(n, bool); front[src] = True; near = np.zeros(n, bool)
for h in range(2):
    front = ((A.T @ front.astype(float)) > 0) & ~near; near |= front
near_types = set(kind[near & (side == "L")])
r_near = ratio[ratio.index.isin(near_types)]
q = lambda x: [round(float(v), 2) for v in np.quantile(x, [0.1, 0.25, 0.5, 0.75, 0.9])]
print("log2(R/L input), equal-count bilateral types. brain-wide n=%d quantiles 10/25/50/75/90: %s" % (len(ratio), q(ratio)))
print("near left E (hop<=2) n=%d: %s" % (len(r_near), q(r_near)))
print("share with R < 0.5 x L: brain %.2f, near %.2f" % ((ratio < -1).mean(), (r_near < -1).mean()))
print("share with R > 2 x L: brain %.2f, near %.2f" % ((ratio > 1).mean(), (r_near > 1).mean()))
pd.set_option("display.width", 200)
show = ["DNb06", "DNp21", "DNg29", "AMMC003", "AMMC004", "CB0986", "ExR4", "GLNO", "WEDPN16_d", "PS059", "DNa02", "AMMC012"]
print(pd.DataFrame({"nL": cnt.L, "nR": cnt.R, "inL": tot.L.round(0), "inR": tot.R.round(0)}).reindex(show).to_string())
