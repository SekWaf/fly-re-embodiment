"""Anatomy (no brain run): where the UpWiNs connect, with what sign, what is left out, and how many steps to the turn cells. usage: tw_out.py"""
import sys; sys.path.insert(0, "src")
import numpy as np, pandas as pd, pyarrow as pa, scipy.sparse as sp
from pathlib import Path
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.brain import malecns as M
w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").to_numpy(str); W = w.W.tocsr(); tot = np.asarray(abs(W).sum(1)).ravel(); R = Path("C:/My Projects (AW)/fly-re-embodiment/runs/brain-feeding/native-controller-pilot/malecns-v1.0")
tr = pd.read_feather(R / M.TRANSMITTERS); tr.body = tr.body.astype(str); nt = tr.set_index("body").consensus_nt
for t in ("SMP353", "SMP354", "SMP355", "SMP356", "SMP108", "MBON13", "MBON14", "MBON07"):
    q = np.flatnonzero(ty == t)
    if not len(q): print(t, "none"); continue
    o = W[:, q]; s = pd.Series(np.asarray(o.sum(1)).ravel()).groupby(ty).sum(); s = s[s != 0]; k = s.abs().sort_values(ascending=False).index[:9]; i = W[q]; si = pd.Series(np.asarray(i.sum(0)).ravel()).groupby(ty).sum(); ki = si.abs().sort_values(ascending=False).index[:8]
    print(t, len(q), "cells; chemical", nt.reindex(w.table.index[q].astype(str)).value_counts(dropna=False).to_dict(), "| contacts out", int(abs(o).sum()), "->", [(a, int(s[a])) for a in k], "| in", int(abs(i).sum()), "<-", [(a, int(si[a])) for a in ki])
A = sp.diags(1 / np.maximum(tot, 1)) @ abs(W); v = np.isin(ty, ["SMP353", "SMP354", "SMP355", "SMP356"]).astype(float); tgt = {t: np.flatnonzero(ty == t) for t in ("DNa02", "DNa01", "DNa03", "DNa11", "LAL013", "PFL3", "FC2B", "hDeltaC", "LAL138")}
for step in range(1, 5): v = A @ v; print("share of input reached after", step, "steps:", {t: f"{v[q].mean():.1e}" for t, q in tgt.items() if len(q)})
