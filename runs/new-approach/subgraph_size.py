"""How big is the smell -> steering/walking/feeding pathway, and how fast does a rate model of it run?"""
import sys, time, json
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa, scipy.sparse as sp
sys.path.insert(0, "src")
from fly_reembodiment.brain import malecns as M

D = Path(r"runs\brain-feeding\native-controller-pilot\malecns-v1.0")
t = M.annotations(D)
tr = pd.read_feather(D / M.TRANSMITTERS, columns=["body", "consensus_nt"]); tr.body = tr.body.astype(str)
signs = tr.set_index("body").consensus_nt.reindex(t.index).map(M.SIGNS).fillna(0).to_numpy(np.int8)
idx = pd.Index(t.index.astype(np.int64))
with pa.memory_map(str(D / M.CONNECTIONS), "r") as h:
    pre, post, w, _ = M._signed_connections(pa.ipc.open_file(h), idx, signs)
n = len(t)
keep = np.abs(w) >= 5
A = sp.csr_matrix((np.ones(keep.sum()), (pre[keep], post[keep])), shape=(n, n))
types = t.type.fillna("").to_numpy()
src = np.flatnonzero(pd.Series(types).str.startswith("ORN_").to_numpy())
targets = {"steer DNa01/02": ("DNa01", "DNa02"), "walk P9/oDN1/DNg13": ("DNp09", "DNp71", "DNg97", "DNg13"),
           "feeding MN9": ("MN9",)}
def bfs(start, M_):
    d = np.full(n, 99); d[start] = 0; front = np.zeros(n, bool); front[start] = True
    for k in range(1, 9):
        nxt = (M_.T @ front.astype(float)) > 0 if False else (front.astype(float) @ M_) > 0
        new = nxt & (d == 99); d[new] = k; front = new
    return d
fwd = bfs(src, A)
out = {"cells": n, "edges>=5": int(keep.sum()), "orns": len(src)}
allt = np.concatenate([np.flatnonzero(np.isin(types, v)) for v in targets.values()])
bwd = bfs(allt, A.T.tocsr())
for name, v in targets.items():
    tg = np.flatnonzero(np.isin(types, v)); out[name + " cells"] = len(tg); out[name + " hops from ORN"] = int(fwd[tg].min())
for K in (4, 5, 6, 7):
    out[f"pathway cells, path <= {K} hops"] = int(((fwd + bwd) <= K).sum())
# rate-model speed on the K=6 subgraph and on the whole brain
W = sp.csr_matrix((w, (pre, post)), shape=(n, n)).T.tocsr()
for label, sel in (("pathway K=6", np.flatnonzero((fwd + bwd) <= 6)), ("whole CNS", np.arange(n))):
    Ws = W[sel][:, sel].tocsr() * 1e-3
    r = np.zeros(len(sel)); tau = 0.02; dt = 0.001; t0 = time.perf_counter()
    for _ in range(1000):
        r += dt / tau * (-r + np.maximum(Ws @ r + 1.0, 0))
    out[f"rate model {label}: wall s per simulated s"] = round(time.perf_counter() - t0, 3)
print(json.dumps(out, indent=1)); json.dump(out, open("runs/new-approach/subgraph_size.json", "w"), indent=1)
