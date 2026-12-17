"""Constrain recurrent gain before transfer; no online adjustment or changed edges.
A group too small to self-excite doesn't change. Groups below are opt-in priors.
"""

from runtime import HERE, torch

# isort: split
import json
import sys

import numpy as np
import scipy.sparse as sp
from rapid import graph, state


def stabilize(parent, out, ceiling=0.85):
    w, p = graph()
    par = state(parent)
    g = par["log_gain"].exp().numpy()[w.type_index]
    o = par["log_out"].exp().numpy()[w.type_index]
    log = []
    for label, match in [
        ("KC", w.table["class"].eq("Kenyon_Cell").to_numpy()),
        ("PFN", np.char.startswith(p.typ, "PFN")),
        ("somatic", w.table.superclass.isin(["vnc_sensory", "cb_sensory"]).to_numpy()),
    ]:
        # Apply only to a type *not* used by a clamped cell (receptor encoding stays identical).
        protected = np.isin(w.type_index, w.type_index[p.inputs])
        active = match & ~protected
        ix = np.flatnonzero(active)
        A = sp.diags(g[ix]) @ w.W[ix][:, ix].maximum(0) @ sp.diags(o[ix])
        A = A.tocsr()
        A.eliminate_zeros()
        # Recurrently connected components, not feedforward edges. Estimate
        # Perron root by power method with a diagonal shift for bipartite loops.
        _n, comp = sp.csgraph.connected_components(A, directed=True, connection="strong")
        for cc in np.flatnonzero(np.bincount(comp) > 1):
            b = np.flatnonzero(comp == cc)
            M = A[b][:, b]
            x = np.ones(len(b))
            for _ in range(100):
                y = M @ x + 0.5 * x
                l = y.max()
                x = y / l
            rho = l - 0.5
            if rho <= ceiling:
                continue
            types = np.unique(w.type_index[ix[b]])
            print(label, len(b), len(types), "rho", round(rho, 3), flush=True)
            log.append(
                {"group": label, "n": len(b), "rho": rho, "types": [w.types[i] for i in types]}
            )
            for param in ["log_gain", "log_out"]:
                par[param][types] += float(0.5 * np.log(ceiling / rho))
    torch.save(par, HERE / (out + ".pt"))
    (HERE / (out + ".condition.json")).write_text(json.dumps(log))


if __name__ == "__main__":
    stabilize(*sys.argv[1:])
