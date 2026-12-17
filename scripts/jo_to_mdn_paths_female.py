"""Observation (wiring only): female map (FlyWire v783) version of jo_to_mdn_paths.py. Signed synapse counts,
two-step via excitatory senders, per JO cell, JO-E (all E subtypes) and JO-C, left vs right antenna."""
from pathlib import Path
import numpy as np
import pandas as pd
import scipy.sparse as sp
from fly_reembodiment.brain.antennal_lobe import load_annotations, load_rows

D = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
a = load_annotations(D)
ids = a.index.astype(str); pos = pd.Series(np.arange(len(ids)), index=ids)
c = load_rows(D)
c = c[c.pre.astype(str).isin(pos.index) & c.post.astype(str).isin(pos.index)]
i = pos[c.pre.astype(str)].to_numpy(); j = pos[c.post.astype(str)].to_numpy()
w = c.synapses.to_numpy(float) * np.where(c.excitatory, 1, -1)
n = len(ids)
M = sp.csr_matrix((w, (i, j)), shape=(n, n))
exc = sp.diags((M.sum(1).A1 > 0).astype(float))
M2 = M @ exc @ M
ct = a.cell_type.fillna("").astype(str).to_numpy(); sd = a.side.fillna("").astype(str).to_numpy()
groups = {f"{z}_{s}": np.where(np.char.startswith(ct.astype(str), f"JO-{z}") & (sd == s))[0] for z in ("C", "E") for s in ("left", "right")}
rows = []
for t in ("DNge027", "DNg22", "DNpe023", "MDN", "DNa02"):
    for s in ("left", "right"):
        tc = np.where((ct == t) & (sd == s))[0]
        rows.append({"target": f"{t}_{s}", **{g: M2[cells][:, tc].sum() / len(cells) for g, cells in groups.items()}})
print({g: len(v) for g, v in groups.items()})
print(pd.DataFrame(rows).set_index("target").round(1).to_string())
