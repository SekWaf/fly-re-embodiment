"""Terminal fit to the original Vrontou et al. MBON means, with all v4 training losses replayed."""

from runtime import HERE

# isort: split
import json
import sys

import numpy as np
from rapid import state
from repair import Recordings


class Align(Recordings):
    def __init__(self):
        super().__init__()
        self.V = [self.columns.index(self.e["odor_c"][n]) for n in self.e["VRO"]]
        self.save = None

    def stats(self, s):
        out = {}
        for name in self.e["MBT"]:
            slot = self.slots[name]
            tid = self.types[self.ti[slot][0]]
            cur = self.current[slot].mean(0).numpy()
            r = np.array(self.measured[name])
            w = self.incident[slot][:, self.ix]
            v = self.initial.numpy() * s["log_out"].exp().numpy()[self.types_all[self.ix], None]
            by = np.asarray(w.mean(0)).ravel() * (v[:, self.V].mean(1) - v[:, 0])
            term = np.bincount(self.ti, weights=by, minlength=len(self.names))
            rank = np.argsort(-abs(term))
            out[name] = {
                "rest": r[0],
                "odor": r[self.V].mean(),
                "gain": float(s["log_gain"][tid].exp()),
                "bias": float(s["bias"][tid]),
                "current": cur.tolist(),
                "strongest": {self.names[k]: round(term[k], 6) for k in rank[:6]},
            }
        return out

    def inspect(self, name):
        s = state(name)
        L = self.simulate(s)
        data = self.stats(s)
        for k, v in data.items():
            print(
                name,
                k,
                round(v["gain"], 2),
                round(v["bias"], 1),
                np.round(v["current"], 4),
                v["strongest"],
                flush=True,
            )
        (HERE / "dev3" / f"{name}.mb.json").write_text(json.dumps({"loss": L, "stats": data}))


if __name__ == "__main__":
    f = Align()
    for x in sys.argv[1:]:
        f.inspect(x)
