"""Report large parameter changes and clipped resting types for interpretation, not fitness."""

from runtime import HERE

# isort: split
import sys

import numpy as np
from rapid import graph, state


def report(names):
    w, p = graph()
    base = state("30")
    for name in names:
        weights = state(name)
        print(name, flush=True)
        for key in ("log_gain", "log_out", "bias"):
            diff = (weights[key] - base[key]).numpy()
            order = np.argsort(-np.abs(diff))
            print(
                key,
                np.sum(np.abs(diff) > 1e-5),
                [(w.types[i], round(float(diff[i]), 3)) for i in order[:6]],
                flush=True,
            )
        path = HERE / (name + ".fields.npy")
        if path.exists():
            for r in np.load(path, mmap_mode="r"):
                x, c = np.unique(p.typ[r[:, 0] >= 199], return_counts=True)
                print(
                    "saturated",
                    c.sum(),
                    [(str(x[j]), int(c[j])) for j in np.argsort(-c)[:6]],
                    flush=True,
                )


if __name__ == "__main__":
    report(sys.argv[1:])
