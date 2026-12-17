"""Did the recordings-only fit really reproduce the relay recordings it was fitted to? Same conditions as fit4.py, whole brain."""
import pandas as pd
from common import *
m, p = build(); typ = p.typ; kl = None
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); kl = w.table["class"].fillna("").astype(str).to_numpy()
OLS = {"DM1": (144, 44.8), "DM4": (170, 16.3), "DL5": (167, 11.8), "VM7d": (163, 12.4)}; glom = np.array(p.glom); pos = {c: i for i, c in enumerate(p.inputs)}; base = p.frame()
cols, want = [base], []
def col(add):
    x = base.copy()
    for j, c in enumerate(p.orn): x[j] += add(glom[j]) * (p.rest[j] > 0)
    return x
for g, (r, s) in OLS.items():
    for x in (10, 30, 100): cols.append(col(lambda k: x * (k == g))); want.append((g, x, r * x**1.5 / (x**1.5 + s**1.5)))
s_ = 10.63 / 190 * (30 + 20 * (len(set(p.glom)) - 1)); cols.append(col(lambda k: 20 + 10 * (k == "DM4"))); want.append(("DM4", "30+public20", 170 * 30**1.5 / (30**1.5 + 16.3**1.5 + s_**1.5)))
X = np.stack(cols, 1); rows = {i: [] for i in range(len(want))}
for b in "RT":
    for d in SEEDS:
        m.load_state_dict(weights(b, d)); net = Batch(m, p, X.shape[1]); net.step(X, 60); R = net.step(X, 20)
        for i, (g, *_ ) in enumerate(want):
            k = (kl == "ALPN") & np.char.startswith(typ, g + "_"); rows[i].append(R[k, i + 1].mean() - R[k, 0].mean())
print(pd.DataFrame([dict(glom=g, receptor=x, real=round(t, 1), R=f"{np.mean(v[:4]):.1f} +- {np.std(v[:4], ddof=1):.1f}", T=f"{np.mean(v[4:]):.1f} +- {np.std(v[4:], ddof=1):.1f}") for (g, x, t), v in zip(want, rows.values())]).to_string())
