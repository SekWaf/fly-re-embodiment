"""Which presynaptic group changes the summed current for the recorded population?"""

from runtime import HERE

# isort: split
import sys

import numpy as np
from rapid import graph, state

w, p = graph()
for name in sys.argv[1:]:
    R = np.load(HERE / (name + ".fields.npy"))[-1]
    s = state(name)
    out = s["log_out"].exp().numpy()[w.type_index]
    g = s["log_gain"].exp().numpy()[w.type_index]
    b = s["bias"].numpy()[w.type_index]
    for t in ["KCa'b'-m", "DNa02", "CvN7", "PFNa", "LAL138"]:
        q = np.flatnonzero((p.typ == t) & (p.side == "left"))
        if len(q) == 0:
            continue
        U = w.W[q].multiply(g[q, None])
        c = U.sum(axis=0).A1 / len(q) * out
        Rc = R[:, 0] if t != "CvN7" else R[:, 14]
        delta = R[:, 3] - R[:, 2]
        contrib = np.bincount(w.type_index, weights=c * Rc)
        evoked = np.bincount(w.type_index, weights=c * delta)

        def top(total):
            return [(w.types[k], round(total[k], 2)) for k in np.argsort(-abs(total))[:6]]

        print(
            name,
            t,
            "rest",
            round(Rc[q].mean(), 2),
            "bias",
            round(b[q].mean(), 2),
            "pre",
            top(contrib),
            "smell",
            top(evoked),
        )
