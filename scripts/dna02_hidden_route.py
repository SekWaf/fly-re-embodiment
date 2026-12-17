"""Observation (saved spike counts of runs/walkmode-silence; no new run): with left PS059 silenced, left-antenna E wind
RAISES left DNa02 (24.5 -> 37.2 Hz). Which senders carry that extra drive? Input change from sender j onto left DNa02 =
w(j -> DNa02_L) x (spikes(j, E_left|PS059_L) - spikes(j, off|PS059_L)), mean over 12 seeds; same for the intact arms
(E_left|none vs off|none). Model graph without the mirror option (as in walkmode-silence)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402

table, pre, post, w = model_graph()
n = len(table)
gid = pd.Series(np.arange(n), index=table.index.astype(str))
kind = table.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(table)])
M = sp.csc_matrix((w.astype(float), (pre, post)), shape=(n, n))
rows, C = [], []
for wk in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-silence/{wk}/trials.json").read_text())
    rows += d["rows"]
    z = np.load(f"runs/walkmode-silence/{wk}/all_counts.npz")
    C.append(z["counts"])
    ids = z["neuron_ids"].astype(str)
C = np.concatenate(C).astype(float)
arm = np.array([r["arm"] for r in rows])
idx = gid.reindex(ids).to_numpy()
ok = ~np.isnan(idx)
idx = idx[ok].astype(int)


def delta(a, b):
    v = np.zeros(n)
    v[idx] = C[arm == a][:, ok].mean(0) - C[arm == b][:, ok].mean(0)
    return v


lab = np.array([f"{k}_{s}" for k, s in zip(kind, side)])
tc = np.flatnonzero((kind == "DNa02") & (side == "L"))
wcol = np.asarray(M[:, tc].sum(1)).ravel()
pd.set_option("display.width", 200)
res = {}
for name, a, b in (("intact: E_left - off", "E_left|none", "off|none"),
                   ("PS059_L silenced: E_left - off", "E_left|PS059_L", "off|PS059_L")):
    d = delta(a, b)
    c = pd.Series(wcol * d).groupby(lab).sum()
    c = c[c.abs() > 0]
    res[name] = c
    print(f"\n{name}: DNa02_L spikes change {d[tc].sum():+.1f}; input change {c.sum():+.0f} "
          f"(positive {c[c > 0].sum():+.0f}, negative {c[c < 0].sum():+.0f})")
    print(c.sort_values(key=np.abs, ascending=False).head(12).round(0).to_string())
both = pd.DataFrame(res).fillna(0)
both["diff"] = both.iloc[:, 1] - both.iloc[:, 0]
print("\nlargest differences (silenced minus intact):")
print(both.reindex(both["diff"].abs().sort_values(ascending=False).index[:12]).round(0).to_string())
