"""Observation (wiring only, no run): which middle cell types carry the two-step and three-step links from the left
antenna's E wind cells to left PS059, and do the mirrored right copies reach right PS059 through the same types?
Male map with the mirror option applied; female map (FlyWire v783) per side as a reference.
Two-step weight via middle cell m = sum over E cells of w(E->m) * w(m->PS059) (excitatory middle cells only)."""
import sys
import numpy as np
import pandas as pd
import scipy.sparse as sp
sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402

table, pre, post, w = model_graph()
n0 = len(table)
ext, p2, q2, w2, rep = malecns.mirror_antenna_wind_cells(table, pre, post, w)
n = len(ext)
kind = ext.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(ext)])
M = sp.csr_matrix((w2.astype(float), (p2, q2)), shape=(n, n))
exc_cell = M.sum(1).A1 > 0
copies = np.arange(n0, n)
eL = np.flatnonzero(np.char.startswith(kind[:n0].astype(str), "JO-E") & (side[:n0] == "L"))
eC = copies[np.char.startswith(kind[copies].astype(str), "JO-E")]
eR = np.flatnonzero(np.char.startswith(kind[:n0].astype(str), "JO-E") & (side[:n0] == "R"))

def two_step(src, tgt_side, target="PS059"):
    tc = np.flatnonzero((kind == target) & (side == tgt_side))
    a = np.asarray(M[src].sum(0)).ravel()            # E -> m
    b = np.asarray(M[:, tc].sum(1)).ravel()          # m -> target
    v = a * b * exc_cell
    s = pd.Series(v).groupby([f"{k}_{s}" for k, s in zip(kind, side)]).sum()
    return s[s != 0].sort_values(key=np.abs, ascending=False), tc

print("PS059 cells per side:", {s: int(((kind == "PS059") & (side == s)).sum()) for s in ("L", "R")})
for lab, src, sd in (("left E -> left PS059", eL, "L"), ("mirrored right E -> right PS059", eC, "R"),
                     ("traced right E -> right PS059", eR, "R"), ("left E -> right PS059", eL, "R"),
                     ("mirrored right E -> left PS059", eC, "L")):
    s, tc = two_step(src, sd)
    d = np.asarray(M[src][:, tc].sum())
    print(f"\n{lab}: direct {d:.0f}; two-step total {s.sum():.0f} (per E cell {s.sum()/len(src):.0f}); top middle types:")
    print(s.head(8).round(0).to_string())

# inputs onto PS059 per side, by sender type (all senders), to see what drives each side
for sd in ("L", "R"):
    tc = np.flatnonzero((kind == "PS059") & (side == sd))
    col = np.asarray(M[:, tc].sum(1)).ravel()
    s = pd.Series(col).groupby([f"{k}_{x}" for k, x in zip(kind, side)]).sum()
    print(f"\nPS059_{sd} total exc {s[s>0].sum():.0f} inh {s[s<0].sum():.0f}; top senders:")
    print(s[s != 0].sort_values(key=np.abs, ascending=False).head(10).round(0).to_string())
