"""Post-freeze development-only response outside the original spread of wind angles."""

from runtime import HERE, build

# isort: split
import json

import numpy as np
from challenge import digest, require, stats
from probe import assay
from rapid import state

ROOT = HERE / "dev3"
ANGLES = [None, 105, -105, 140, -140, 165, -165, 179, -179]


def reduce(data):
    trials = data["trials"]
    bins = data["summary"]
    out = {}
    for b in bins:
        c = b["counts"]
        for j, (a, stim) in enumerate(trials):
            if j >= len(ANGLES) * 3:
                break
            for side, sign in [("left", 1), ("right", -1)]:
                require(
                    (c["orn_" + side][j] > c["orn_" + side][0] + 0.01) == (stim != "air"), "odor"
                )
                require(c["legs_" + side][j] > 0, "leg")
                require((c["C_" + side][j] > 0) == bool(a and (a * sign > 0 or abs(a) > 135)), "C")
                require((c["E_" + side][j] > 0) == bool(a and a * sign < 0 and abs(a) < 135), "E")
                require(c["taste_" + side][j] == c["mouth_" + side][j] == 0, "sugar")
            if a:
                require((c["C_left"][j] - c["C_right"][j]) * a > 0, "side")
    for j, (a, stim) in enumerate(trials[: len(ANGLES) * 3]):
        key = f"{a}_{stim}_"
        for k in bins[0]["counts"]:
            out[key + k] = sum(b["counts"][k][j] for b in bins[1:3])
        y = {
            k: float(np.mean([b["hz"][k][j] for b in bins[1:3]]))
            for k in ("yaw", "DNa02_left", "DNa02_right")
        }
        out[key + "raw"] = y["yaw"]
        out[key + "lean"] = y["DNa02_left"] - y["DNa02_right"]
        if a:
            for k in ("raw", "lean"):
                out[key + "signed_" + k] = np.sign(a) * (
                    out[key + k] - out["None_" + stim + "_" + k]
                )
            out[key + "effect"] = out[key + "signed_raw"] - out[f"{a}_air_signed_raw"]
    return out


def main():
    hashes = json.loads((ROOT / "ja/held.json").read_text())["hashes"]
    m, p = build("cuda", 15.0, compact=True)
    rows = []
    for d in range(31, 35):
        name = f"dev3/ja{d}"
        require(digest(HERE / (name + ".pt")) == hashes[str(d)], "sha")
        m.load_state_dict(state(name))
        r = assay(m, p, name, ANGLES, level=0.065, novel=True)
        rows.append(reduce(r))
        (ROOT / f"ja{d}.rear.json").write_text(json.dumps(r, allow_nan=False))
    result = {k: stats([r[k] for r in rows]) for k in rows[0]}
    (ROOT / "rear.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
