"""Which chemical does each input cell of the goal circuit use, and how many of its contacts does our model leave out (sign 0)? usage: dropped.py"""
import sys; sys.path.insert(0, "src")
import numpy as np, pandas as pd, pyarrow as pa
from pathlib import Path
from fly_reembodiment.brain import malecns as M
R = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"); R = R if R.exists() else Path("C:/My Projects (AW)/fly-re-embodiment") / R
T = M.annotations(R); tr = pd.read_feather(R / M.TRANSMITTERS); tr.body = tr.body.astype(str); nt = tr.set_index("body").consensus_nt.reindex(T.index).astype(object).fillna("unknown").to_numpy(str); tyn = [c for c in T.columns if c in ("type", "cell_type")][0]; ty = T[tyn].astype(object).fillna("").to_numpy(str)
pre_ids = pd.Index(T.index.astype(np.int64)); post_t = {t: np.char.startswith(ty, t) for t in ("hDeltaK", "hDeltaC", "hDeltaB", "FC2", "PFL3", "PFNa", "PFG")}
with pa.memory_map(str(R / M.CONNECTIONS), "r") as h:
    f = pa.ipc.open_file(h); names = f.schema.names; print(names); A = {t: {} for t in post_t}
    a, b, c = [n for n in names if "pre" in n][0], [n for n in names if "post" in n][0], [n for n in names if "weight" in n or "count" in n or "syn" in n][0]
    for k in range(f.num_record_batches):
        rb = f.get_batch(k); x, y, v = (rb.column(names.index(n)).to_numpy(zero_copy_only=False) for n in (a, b, c)); i, j = pre_ids.get_indexer(x.astype(np.int64)), pre_ids.get_indexer(y.astype(np.int64)); ok = (i >= 0) & (j >= 0); i, j, v = i[ok], j[ok], v[ok]
        for t, mk in post_t.items():
            s = mk[j]
            for kk, vv in pd.Series(v[s]).groupby([ty[i[s]], nt[i[s]]]).sum().items(): A[t][kk] = A[t].get(kk, 0) + vv
for t, d in A.items():
    s = pd.Series(d).sort_values(ascending=False); tot = s.sum(); z = s[[k[1] not in M.SIGNS for k in s.index]]; print(f"{t}: {int(tot)} contacts in; left out (no fast excite/inhibit sign): {100 * z.sum() / tot:.0f}% |", ", ".join(f"{k[0] or '?'} {k[1]} {100 * v / tot:.1f}%" for k, v in z[:9].items())); print("     largest:", ", ".join(f"{k[0] or '?'} {k[1]} {100 * v / tot:.1f}%" for k, v in s[:12].items()))
