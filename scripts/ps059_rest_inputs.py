"""Usage: ps059_rest_inputs.py [TARGET_TYPE] (default PS059; columns are labelled PS059_L/R but mean target L/R).
Observation (saved counts of runs/walkmode-entry; mirrored model graph; no new run). (1) Resting input to PS059 per
side: weight x wind-off spikes (off|as_is), by sender type labelled same/other side; left vs right. (2) Input change to
left PS059 under E_right|boost_R vs off|boost_R (why left PS059 rises when the mirror loop is on).
The boost_R weight change touches only AMMC012 -> PS234/PS261 edges, none onto PS059, so the as_is graph is used."""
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
ext, p2, q2, w2, rep = malecns.mirror_antenna_wind_cells(table, pre, post, w)
n = len(ext)
gid = pd.Series(np.arange(n), index=ext.index.astype(str))
kind = ext.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(ext)])
M = sp.csc_matrix((w2.astype(float), (p2, q2)), shape=(n, n))
rows, C = [], []
for wk in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-entry/{wk}/trials.json").read_text())
    rows += d["rows"]
    z = np.load(f"runs/walkmode-entry/{wk}/all_counts.npz")
    C.append(z["counts"])
    ids = z["neuron_ids"].astype(str)
C = np.concatenate(C).astype(float)
arm = np.array([r["arm"] for r in rows])
idx = gid.reindex(ids).to_numpy()
ok = ~np.isnan(idx)
idx = idx[ok].astype(int)


def mean(a):
    v = np.zeros(n)
    v[idx] = C[arm == a][:, ok].mean(0)
    return v


flip = {"L": "R", "R": "L"}
pd.set_option("display.width", 200)


TGT = sys.argv[1] if len(sys.argv) > 1 else "PS059"


def by_sender(vec, s):
    tc = np.flatnonzero((kind == TGT) & (side == s))
    wcol = np.asarray(M[:, tc].sum(1)).ravel()
    rel = np.where(side == s, "same", np.where(side == flip[s], "other", "mid"))
    return pd.Series(wcol * vec).groupby(pd.Series([f"{k}|{r}" for k, r in zip(kind, rel)])).sum()


off = mean("off|as_is")
rest = pd.DataFrame({"PS059_L": by_sender(off, "L"), "PS059_R": by_sender(off, "R")}).fillna(0)  # columns = target L/R
rest["L-R"] = rest.PS059_L - rest.PS059_R
print(f"[{TGT}] Resting input (weight x wind-off spikes per 4 s); totals:", rest[["PS059_L", "PS059_R"]].sum().round(0).to_dict())
print("positive part:", rest[["PS059_L", "PS059_R"]].clip(lower=0).sum().round(0).to_dict(),
      "negative part:", rest[["PS059_L", "PS059_R"]].clip(upper=0).sum().round(0).to_dict())
print(rest.reindex(rest["L-R"].abs().sort_values(ascending=False).index[:14]).round(0).to_string())
d = mean("E_right|boost_R") - mean("off|boost_R")
c = by_sender(d, "L")
c = c[c.abs() > 0]
print(f"\nLeft PS059 input change, E_right|boost_R - off|boost_R: total {c.sum():+.0f}")
print(c.sort_values(key=np.abs, ascending=False).head(12).round(0).to_string())
