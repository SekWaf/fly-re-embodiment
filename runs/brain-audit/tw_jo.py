"""Anatomy + fitted strengths (no brain run): how strongly do the two wind-feeling groups (zone C, zone E) connect, per side? usage: tw_jo.py FILE..."""
import sys; sys.path[:0] = ["src", "runs/astra63", "runs/brain-audit"]
import math, numpy as np, pandas as pd, torch
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.rate_loop import Ports
w = load_wiring("left_orns+even"); p = Ports(w, 15.0); ty = w.table.type.fillna("").to_numpy(str); sd = w.side; W = w.W.tocsr(); ids = {str(b): i for i, b in enumerate(w.table.index)}; tot = np.asarray(abs(W).sum(1)).ravel()
for z in ("C", "E"):
    for s in ("left", "right"):
        q = np.array([int(b) for b in p.jo[z, s]]); o = W[:, q]; a = np.asarray(abs(o).sum(1)).ravel(); k = pd.Series(a).groupby(ty).sum().sort_values(ascending=False).head(8)
        print(z, s, "cells", len(q), "contacts out", int(a.sum()), "| cells getting >= 5% of input from them", int((a > .05 * np.maximum(tot, 1)).sum()), "| types", sorted(set(ty[q])), "->", [(t, int(v)) for t, v in k.items()])
for f in sys.argv[1:]:
    d = torch.load(f, map_location="cpu", weights_only=True); print(f.split("/")[-1], {k: tuple(v.shape) if hasattr(v, "shape") else v for k, v in d.items()})
