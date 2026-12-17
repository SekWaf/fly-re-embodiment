"""Observation (not a test): do the steering cells of the central complex carry wind and smell in each brain? Reads the saved held-still runs c_*.npy."""
import sys, glob, re
import numpy as np, pandas as pd
sys.path.insert(0, "src")
from fly_reembodiment.brain.ratemodel import load_wiring
t = load_wiring("left_orns+even").table; typ = t["type"].fillna("").to_numpy(str)
W = [45, -45, 90, -90, 135, -135, 166, -166]
def layout(n): return [(a, s) for s in (0., .135) for a in ([None] + W if n == 18 else [None, 0, 45, -45, 90, -90, 135, -135, 166, -166, 180])]
pat = ["EPG", "PEN", "PEG", "Delta7", "PFNd", "PFNv", "PFNa", "PFNp", "PFNm", "hDeltaC", "hDeltaB", "hDeltaK", "FC1", "FC2", "PFR", "PFL2", "PFL3", "PFL1", "FB5", "FB4", "LAL138", "LNOa", "LCNOp", "ER1", "ER3a"]
rows = []
for f in sorted(glob.glob("runs/brain-audit/out/c_[RTF]*.npy")):
    r = np.load(f); n = re.search(r"c_(\w+)\.npy", f)[1]
    ix = {c: i for i, c in enumerate(layout(r.shape[1]))}
    w = r[:, [ix[(a, 0.)] for a in W]]; ws = r[:, [ix[(a, .135)] for a in W]]
    for q in pat:
        c = np.char.startswith(typ, q)
        if not c.any(): continue
        rows.append(dict(brain=n, cells=q, n=c.sum(), rest=r[c, 0].mean(), tune=np.ptp(w[c], 1).mean(), tune_smell=np.ptp(ws[c], 1).mean(), smell=np.abs(r[c, ix[(None, .135)]] - r[c, 0]).mean(), spread=r[c, 0].std()))
d = pd.DataFrame(rows); d["fam"] = d.brain.str[0]
print(d.pivot_table(index=["cells", "n"], columns="fam", values=["rest", "tune", "tune_smell", "smell"]).round(1).to_string())
