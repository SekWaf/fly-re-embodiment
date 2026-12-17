"""Which connections set the goal cells and steering? Share of synapse contacts by partner type, from the wiring. usage: goal_inputs.py"""
import sys; sys.argv = ["x"]
from common import *
from h_compass import ty, w
import scipy.sparse as sp
W = w.W.tocsr()
for T in ("PFNa", "hDeltaK", "hDeltaC", "FC2", "PFL3", "DNa02"):
    post = np.flatnonzero(np.char.startswith(ty, T)); s = np.asarray(W[post].sum(0)).ravel(); a = np.asarray(abs(W[post]).sum(0)).ravel(); tot = a.sum(); d = {}
    for i in np.flatnonzero(a): k = ty[i] or "(untyped)"; x = d.setdefault(k, [0, 0]); x[0] += a[i]; x[1] += s[i]
    print(T, len(post), "cells | input types", len(d), "|", ", ".join(f"{k} {100 * v[0] / tot:.0f}%{'+' if v[1] > 0 else '-'}" for k, v in sorted(d.items(), key=lambda q: -q[1][0])[:14]))
