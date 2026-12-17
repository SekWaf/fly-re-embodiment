"""Wiring-only checks of the mirror-dilution hypothesis (advisor 4, checks A-C). Observation, not a test.
A: for the largest ipsi-gap types (runs/walkmode-mirror/mirror_break.csv), cells per side and per group.
B: per left target of the left E wind cells: summed E weight, number of right counterparts, spikes (E_left arm, left
   cell) and per right counterpart (E_right mirrored arm).
C: AMMC003 -> PS059 and PS059 -> DNa02 weights per side; also all inputs to PS059 per side by sender type (top)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402
from fly_reembodiment.senses import JO_WIND_ZONES  # noqa: E402

table, pre, post, w = model_graph()
ids = table.index.astype(str)
kind = table.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(table)])
group = table.group.to_numpy(float)
gap = pd.read_csv("runs/walkmode-mirror/mirror_break.csv", index_col=0)
top = gap.reindex(gap.ipsi_gap.abs().sort_values(ascending=False).index[:25])
print("== A: cells per side for the largest ipsi-gap types (gap = left response to E_left - right response to mirrored E_right)")
rowsA = []
for t, r in top.iterrows():
    m = kind == t
    rowsA.append({"type": t, "ipsi_gap": round(r.ipsi_gap), "nL": int((m & (side == "L")).sum()), "nR": int((m & (side == "R")).sum()),
                  "groups": len(set(group[m][np.isfinite(group[m])]))})
A = pd.DataFrame(rowsA).set_index("type"); print(A.to_string())
print("left-biased (gap>0): nL<nR in", int(((A.ipsi_gap > 0) & (A.nL < A.nR)).sum()), "of", int((A.ipsi_gap > 0).sum()),
      "| equal counts:", int(((A.ipsi_gap > 0) & (A.nL == A.nR)).sum()))
print("right-biased (gap<0): nL>nR in", int(((A.ipsi_gap < 0) & (A.nL > A.nR)).sum()), "of", int((A.ipsi_gap < 0).sum()),
      "| equal counts:", int(((A.ipsi_gap < 0) & (A.nL == A.nR)).sum()))
# B
wind_types = {t for ts in JO_WIND_ZONES.values() for t in ts}
eL = np.flatnonzero(np.isin(kind, list(wind_types)) & (side == "L") & (kind != "") & np.char.startswith(kind.astype(str), "JO-E"))
m = np.isin(pre, eL)
tw = pd.Series(w[m]).groupby(post[m]).sum()
mirror = malecns._counterparts(table)
rows, C = [], []
for wk in ("w1", "w2"):
    rows += json.loads(Path(f"runs/walkmode-mirror/{wk}/trials.json").read_text())["rows"]
    z = np.load(f"runs/walkmode-mirror/{wk}/all_counts.npz"); C.append(z["counts"]); nid = z["neuron_ids"].astype(str)
C = np.concatenate(C).astype(float); arm = np.array([r["arm"] for r in rows]); pos = {k: i for i, k in enumerate(nid)}
d = lambda a, c: C[arm == a][:, pos[ids[c]]].mean() - C[arm == "off"][:, pos[ids[c]]].mean()
B = []
for c, wt in tw.sort_values(ascending=False).head(40).items():
    cp = mirror(int(c))
    B.append({"cell": ids[c], "type": kind[c], "side": side[c], "E_weight": round(float(wt)), "n_counterparts": len(cp),
              "left_dspk": round(d("E_left", c), 1), "right_dspk": [round(d("E_right", q), 1) for q in cp]})
B = pd.DataFrame(B); pd.set_option("display.width", 220)
print("\n== B: top 40 targets of left E cells (summed model weight), counterparts, spike changes")
print(B.to_string(index=False))
print("weight share by number of counterparts:", (B.groupby("n_counterparts").E_weight.sum() / B.E_weight.sum()).round(2).to_dict())
# C
def wsum(pt, ps, qt, qs):
    a = (kind[pre] == pt) & (side[pre] == ps) & (kind[post] == qt) & (side[post] == qs)
    return round(float(w[a].sum()))
print("\n== C: weights")
for s in ("L", "R"):
    print(s, "AMMC003->PS059", wsum("AMMC003", s, "PS059", s), "| PS059->DNa02 same side", wsum("PS059", s, "DNa02", s),
          "| PS059->DNa02 other side", wsum("PS059", s, "DNa02", "R" if s == "L" else "L"))
i521 = np.flatnonzero(ids == "521009")[0]
print("521009 -> PS059 L/R:", round(float(w[(pre == i521) & np.isin(post, np.flatnonzero((kind == "PS059") & (side == "L")))].sum())),
      round(float(w[(pre == i521) & np.isin(post, np.flatnonzero((kind == "PS059") & (side == "R")))].sum())))
for s in ("L", "R"):
    cells = np.flatnonzero((kind == "PS059") & (side == s)); m = np.isin(post, cells)
    lab = np.array([f"{kind[p] or '?'}_{side[p]}" for p in pre[m]])
    top_in = pd.Series(w[m]).groupby(lab).sum()
    print(f"PS059_{s} inputs total {top_in.sum():.0f}; top by |w|:", top_in.reindex(top_in.abs().sort_values(ascending=False).index[:8]).round(0).to_dict())
