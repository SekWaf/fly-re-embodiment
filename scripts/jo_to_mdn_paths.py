"""Observation (wiring only, no runs): signed synapse weight from each JO wind group (C/E, left/right antenna) to
the cells on the wind-brake route, direct and via one intermediate (2-step weight = sum over k of w(JO->k) x w(k->target),
excitatory intermediates only). Per JO cell and per group, so cell-count and per-cell wiring can be told apart."""
import sys
import numpy as np
import pandas as pd
import scipy.sparse as sp
sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402
import walkmode_run as WM  # noqa: E402

table, pre, post, w = model_graph()
n = len(table)
kind = table.type.fillna("").astype(str).to_numpy()
side = np.asarray(malecns._side(table))
M = sp.csr_matrix((w, (pre, post)), shape=(n, n))
_, _, _, _, wind, _ = WM.build()
pos = {str(c): i for i, c in enumerate(table.index.astype(str))}
groups = {f"{z}_{s}": [pos[str(c)] for c in ids] for (z, s), ids in wind.encoder.ids.items()}
exc_mid = sp.diags((M.sum(1).A1 > 0).astype(float))  # crude: intermediates with net excitatory output
M2 = M @ exc_mid @ M
targets = ["GNG316", "DNge027", "DNg22", "DNpe023", "MDN", "DNa02", "DNae005", "WED004"]
rows = []
for g, cells in groups.items():
    for t in targets:
        for s in ("L", "R"):
            tc = np.where((kind == t) & (side == s))[0]
            if not len(tc): continue
            d1 = M[cells][:, tc].sum(); d2 = M2[cells][:, tc].sum()
            rows.append({"JO": g, "n_JO": len(cells), "target": f"{t}_{s}", "direct": d1, "two_step": d2,
                         "two_step_per_JO_cell": d2 / len(cells)})
df = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(df.pivot(index="target", columns="JO", values="two_step").round(0).to_string())
print("\nper JO cell:\n" + df.pivot(index="target", columns="JO", values="two_step_per_JO_cell").round(1).to_string())
print("\ndirect:\n" + df.pivot(index="target", columns="JO", values="direct").round(0).to_string())
df.to_csv("runs/walkmode/jo_to_route.csv")
