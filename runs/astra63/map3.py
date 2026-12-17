import numpy as np
from focus import graph
from rapid import state

w, p = graph()
for name in [
    "DNge123",
    "DNa01",
    "DNa02",
    "SAD008",
    "AN03A008",
    "LAL138",
    "MBON11",
    "MBON18",
    "MBON06",
]:
    ix = np.flatnonzero(p.typ == name)
    j = ix[p.side[ix] == "left"]
    print(name, ix, len(j))
    for d in range(31, 35):
        s = state(f"fast{d}")
        g = s["log_gain"].exp().numpy()[w.type_index]
        o = s["log_out"].exp().numpy()[w.type_index]
        b = s["bias"].numpy()[w.type_index]
        M = w.W[j].multiply(g[j, None]).multiply(o[None, :]).tocsr()
        R = M - M[:, w.twin]
        T = R.maximum(0).mean(0).A1
        K = np.bincount(w.type_index, weights=T)
        L = np.argsort(-K)[:5]
        print(
            d,
            "g/o/b",
            round(float(g[j[0]]), 3),
            round(float(o[j[0]]), 3),
            round(float(b[j[0]]), 3),
            "self",
            np.round(R[:, j].toarray().sum(1), 3),
            [(w.types[k], round(K[k], 3)) for k in L],
        )
