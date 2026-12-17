"""Rate model of the whole CNS: wall time per simulated second for 1 vs 48 trials run together (CPU)."""
import sys, time, json
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa, scipy.sparse as sp
sys.path.insert(0, "src")
from fly_reembodiment.brain import malecns as M
D = Path(r"runs\brain-feeding\native-controller-pilot\malecns-v1.0")
t = M.annotations(D)
tr = pd.read_feather(D / M.TRANSMITTERS, columns=["body", "consensus_nt"]); tr.body = tr.body.astype(str)
signs = tr.set_index("body").consensus_nt.reindex(t.index).map(M.SIGNS).fillna(0).to_numpy(np.int8)
with pa.memory_map(str(D / M.CONNECTIONS), "r") as h:
    pre, post, w, _ = M._signed_connections(pa.ipc.open_file(h), pd.Index(t.index.astype(np.int64)), signs)
n = len(t)
W = (sp.csr_matrix((w.astype(np.float32), (post, pre)), shape=(n, n)) * np.float32(1e-3)).tocsr()
sp.save_npz("runs/new-approach/W_malecns.npz", W)
out = {}
for B in (1, 48):
    R = np.zeros((n, B), np.float32); t0 = time.perf_counter()
    for _ in range(200):
        R += np.float32(0.05) * (-R + np.maximum(W @ R + 1.0, 0))
    out[f"batch {B}: wall s per simulated s (1 ms steps)"] = round((time.perf_counter() - t0) * 5, 2)
    out[f"batch {B}: wall s per trial-second"] = round((time.perf_counter() - t0) * 5 / B, 3)
print(json.dumps(out, indent=1))
