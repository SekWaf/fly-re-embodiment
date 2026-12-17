"""Held-still oral pulse series. No fitted target or body intervention."""

from runtime import HERE, build

# isort: split
import json

import numpy as np
from challenge import digest, require, stats
from fleet import Batch
from focus import leg_replay
from rapid import state

ROOT = HERE / "dev3"
DUR = (0, 1, 2, 4, 8, 16, 32)
ARMS = [(feet, n) for feet in [0, 1] for n in DUR]


def assay(m, p):
    p.reset()
    frames = leg_replay(p, "active-24209-left")
    net = Batch(m, p, len(ARMS))
    net.step([p.frame()] * len(ARMS), 80)
    rows = p.positions(p.circuit["pump_motor_ids"])
    hz = []
    inputs = []
    for j in range(80):
        leg = dict(zip(p.mech_pos, frames[j + 50], strict=True))
        X = [
            p.frame(
                (0.135, 0.135),
                feet=("lf", "rf") if feet and j >= 10 else (),
                mouth=30 <= j < 30 + n,
                leg_hz=leg,
            )
            for feet, n in ARMS
        ]
        outputs = net.step(X)
        for (feet, n), (_, c) in zip(ARMS, outputs, strict=True):
            for s in ["left", "right"]:
                require(c["orn_" + s] > 0 and c["C_" + s] == c["E_" + s] == 0, "odor/JO")
                require((c["mouth_" + s] > 0) == (30 <= j < 30 + n), "mouth")
                require((c["taste_" + s] > 0) == bool(feet and j >= 10), "feet")
            for k, v in c.items():
                if not k.startswith(("mouth", "taste")):
                    require(np.isclose(v, outputs[0][1][k]), k)
        inputs.append([c for r, c in outputs])
        hz.append([float(r[rows].sum()) for r, c in outputs])
    data = {}
    for col, (feet, n) in enumerate(ARMS):
        key = f"{feet}_{n}_"
        rate = np.array(hz)[:, col]
        pump = np.convolve(rate, np.ones(10) * 0.02)[:80]
        data[key + "peak"] = float(pump.max())
        data[key + "gain"] = float(pump.max()) - data[f"{feet}_0_peak"]
        data[key + "during"] = float(pump[29 : 29 + n].max()) if n else 0.0
        data[key + "qualified"] = int(data[key + "during"] >= 3)
        for k in inputs[0][col]:
            data[key + k] = sum(t[col][k] for t in inputs)
    for feet, n in ARMS:
        data[f"{feet}_{n}_deficit"] = data[f"{feet}_32_peak"] - data[f"{feet}_{n}_peak"]
    return data


def main():
    hashes = json.loads((ROOT / "ja/held.json").read_text())["hashes"]
    m, p = build("cuda", 15.0, compact=True)
    rows = []
    for d in range(31, 35):
        name = f"dev3/ja{d}"
        require(digest(HERE / (name + ".pt")) == hashes[str(d)], "sha")
        m.load_state_dict(state(name))
        rows.append(assay(m, p))
        print(d, flush=True)
    result = {k: stats([r[k] for r in rows]) for k in rows[0]}
    (ROOT / "contact.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
