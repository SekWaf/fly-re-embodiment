"""Observation: in a plain rate model of the whole MaleCNS, how do turn-cell (DNa02) left/right balance and
side response depend on the single global synapse gain? (No fitting; same wiring as the spiking model.)"""
import sys, json, time
from pathlib import Path
import numpy as np, pandas as pd, scipy.sparse as sp
sys.path.insert(0, "src")
from fly_reembodiment.brain import malecns as M
D = Path(r"runs\brain-feeding\native-controller-pilot\malecns-v1.0")
t = M.annotations(D)
W = sp.load_npz("runs/new-approach/W_malecns.npz") * 1e3   # signed synapse counts, post x pre
W = W.astype(np.float32).tocsr()
typ = t.type.fillna("").to_numpy(); side = t.side.to_numpy()
orn = np.char.startswith(typ.astype(str), "ORN_")
vin = np.isin(typ, ["ORN_DM1", "ORN_DM2", "ORN_DM4", "ORN_DM5", "ORN_DL2v", "ORN_VM2", "ORN_VA6"])  # vinegar-ish set
dna02 = {s: np.flatnonzero((typ == "DNa02") & (side == s)) for s in ("left", "right")}
def run(g, odor_side, T=0.4, dt=0.002, tau=0.02):
    n = W.shape[0]; r = np.zeros(n, np.float32)
    I = np.zeros(n, np.float32); I[orn & (side != None)] = 8.0
    if odor_side: I[vin & (side == odor_side)] += 40.0
    for _ in range(int(T / dt)):
        r += dt / tau * (-r + np.clip(g * (W @ r) + I, 0, 200))
    return {s: float(r[i].mean()) for s, i in dna02.items()}, float(np.mean(r > 1)), bool(np.isfinite(r).all())
out = []
for g in (0.002, 0.005, 0.01, 0.02, 0.04, 0.08):
    row = {"g": g}
    for o in (None, "left", "right"):
        d, active, ok = run(g, o)
        row[str(o)] = {"DNa02_L": round(d["left"], 2), "DNa02_R": round(d["right"], 2), "frac_cells_active": round(active, 3)}
    out.append(row); print(json.dumps(row), flush=True)
json.dump(out, open("runs/new-approach/gain_lean.json", "w"), indent=1)
