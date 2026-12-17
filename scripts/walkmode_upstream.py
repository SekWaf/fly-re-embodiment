"""Observation: one level upstream of named cell types in runs/walkmode (walking mode on, smell 0).
Change in input (weight x sender spikes) between right-wind and left-wind arms, per sender type and side."""
import sys
import numpy as np
import pandas as pd
sys.argv = [sys.argv[0], "0"] + sys.argv[1:]
import importlib.util
spec = importlib.util.spec_from_file_location("t", "scripts/walkmode_input_trace.py")
exec(open("scripts/walkmode_input_trace.py").read().split("tgt = {")[0])
for t in sys.argv[2:]:
    for s in ("L", "R"):
        cells = np.where((kind == t) & (side == s))[0]
        if not len(cells): continue
        m = np.isin(post, cells); p, ww = pre[m], w[m]
        lab = np.array([f"{kind[i] or '?'}_{side[i]}" for i in p])
        d = pd.DataFrame({wd: pd.Series(ww * A[wd][p]).groupby(lab).sum() for wd in A})
        d["right-left"] = d["right"] - d["left"]
        print(f"\n== {t}_{s}: spikes off/left/right {[round(A[wd][cells].sum(),1) for wd in A]}")
        print(d.reindex(d["right-left"].abs().sort_values(ascending=False).index[:8]).round(0).to_string())
