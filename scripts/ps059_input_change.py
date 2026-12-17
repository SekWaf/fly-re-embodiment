"""Usage: ps059_input_change.py [TYPE] [SIDE for E_left]. Observation (saved spike counts, runs/walkmode-mirror; no new run): split the change in each PS059 side's synaptic
input into its sender cells. Input change from sender j = w(j -> PS059 side) x (spikes(j, arm) - spikes(j, wind off)),
mean over 12 seeds; signed weights of the mirrored model graph. Compares left PS059 under E_left with right PS059 under
mirrored E_right (mirror-symmetric wiring predicts the same senders with sides swapped)."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import scipy.sparse as sp
sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402

table, pre, post, w = model_graph()
ext, p2, q2, w2, rep = malecns.mirror_antenna_wind_cells(table, pre, post, w)
n = len(ext)
gid = pd.Series(np.arange(n), index=ext.index.astype(str))
kind = ext.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(ext)])
M = sp.csr_matrix((w2.astype(float), (p2, q2)), shape=(n, n))
rows, C = [], []
for wk in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-mirror/{wk}/trials.json").read_text()); rows += d["rows"]
    z = np.load(f"runs/walkmode-mirror/{wk}/all_counts.npz"); C.append(z["counts"]); ids = z["neuron_ids"].astype(str)
C = np.concatenate(C).astype(float)
arm = np.array([r["arm"] for r in rows])
idx = gid.reindex(ids).to_numpy()
ok = ~np.isnan(idx); idx = idx[ok].astype(int)
mean = {a: C[arm == a][:, ok].mean(0) for a in ("off", "E_left", "E_right")}
dl = np.zeros(n); dr = np.zeros(n)
dl[idx] = mean["E_left"] - mean["off"]; dr[idx] = mean["E_right"] - mean["off"]
T = sys.argv[1] if len(sys.argv) > 1 else "PS059"
flip = {"L": "R", "R": "L"}
lab = np.array([f"{k}_{s}" for k, s in zip(kind, side)])
S0 = sys.argv[2] if len(sys.argv) > 2 else "L"
for name, d, sd in ((f"E_left -> {T}_{S0}", dl, S0), (f"E_right mirrored -> {T}_{flip[S0]}", dr, flip[S0])):
    tc = np.flatnonzero((kind == T) & (side == sd))
    wcol = np.asarray(M[:, tc].sum(1)).ravel()
    contrib = pd.Series(wcol * d).groupby(lab).sum()
    contrib = contrib[contrib.abs() > 0]
    print(f"\n{name}: target spikes change (sum over cells) {d[tc].sum():+.1f}; input change total {contrib.sum():+.0f} "
          f"(exc senders {contrib[contrib > 0].sum():+.0f}, net from inhibitory/negative {contrib[contrib < 0].sum():+.0f})")
    print(contrib.sort_values(key=np.abs, ascending=False).head(12).round(0).to_string())
