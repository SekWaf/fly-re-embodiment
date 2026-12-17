"""Plan part C, first relay: is vinegar still vinegar after the first relay cells? Compare with Olsen 2010's published relay rule on the same receptor rates."""
import json, pandas as pd
from common import *
from c_trace import COND
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.rate_loop import Ports, SPONT
w = load_wiring("left_orns+even"); p = Ports(w, 15.0); typ = p.typ; kl = w.table["class"].fillna("").astype(str).to_numpy()
i0, i1 = COND.index((None, 0.)), COND.index((None, .135)); OLS = {"DM1": (144, 44.8), "DM4": (170, 16.3), "DL5": (167, 11.8), "VM7d": (163, 12.4)}
add = {g: v * .135 for g, v in zip(p.glom, p.pattern) if v}; s = 10.63 / 190 * sum(.135 * v for v in {g: x for g, x in zip(p.glom, p.pattern)}.values())
print("summed receptor-type increment", round(sum(add.values())), "Hz; lateral term", round(s, 1))
rows = []
for g, x in sorted(add.items(), key=lambda t: -t[1])[:14]:
    m = (kl == "ALPN") & np.char.startswith(typ, g + "_"); pr = None
    rm, sg = OLS.get(g, (165, 13)); pr = rm * x**1.5 / (x**1.5 + sg**1.5 + s**1.5)
    r = {"glom": g, "receptor +Hz": round(x, 1), "relay published rule +Hz": round(pr, 1)}
    for b in "RT": v = [float((lambda R: (R[m, i1] - R[m, i0]).mean())(np.load(OUT / f"c_{b}{d}.npy"))) for d in SEEDS]; r[b] = f"{np.mean(v):.1f} +- {np.std(v, ddof=1):.1f}"
    rows.append(r)
print(pd.DataFrame(rows).to_string())
jo = {k: [round(float(np.load(OUT / "c_T31.npy")[ids, COND.index((a, 0.))].mean()), 1) for a in (45, 90, 135, 166, 180)] for k, ids in {f"{z}_{s}": p.jo[z, s] for z in "CE" for s in ("left", "right")}.items()}
print("wind cells, Hz per cell at 45 90 135 166 180 deg", jo)
