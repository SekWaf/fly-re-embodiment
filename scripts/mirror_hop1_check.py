"""Observation: for first-relay types that respond to left E cells but not to their mirrored copies, compare the summed
weight left E -> left cells with mirrored copies -> right cells (mirror rule applied to the model graph), and the
cells' other excitatory/inhibitory input totals per side."""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402

table, pre, post, w = model_graph()
n0 = len(table)
ext, p2, q2, w2, rep = malecns.mirror_antenna_wind_cells(table, pre, post, w)
kind = ext.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(ext)])
copies = np.arange(n0, len(ext))
eL = np.flatnonzero(np.char.startswith(kind[:n0].astype(str), "JO-E") & (side[:n0] == "L"))
eC = copies[np.char.startswith(kind[copies].astype(str), "JO-E")]
for t in ("AMMC003", "AMMC004", "CB0986", "DNp21", "DNg29", "DNb06", "AMMC012", "DNp73"):
    out = []
    for s, srcs in (("L", eL), ("R", eC)):
        cells = np.flatnonzero((kind == t) & (side == s))
        m = np.isin(q2, cells)
        fromE = w2[m & np.isin(p2, srcs)].sum()
        per = [round(float(w2[(q2 == c) & np.isin(p2, srcs)].sum())) for c in cells]
        other = w2[m & ~np.isin(p2, np.r_[eL, copies])]
        out.append(f"{s}: E->cells {fromE:.0f} per cell {per}; other exc {other[other > 0].sum():.0f} inh {other[other < 0].sum():.0f}")
    print(t, " | ".join(out))
