"""No trained activity. Exercise sealed pipeline with fabricated outputs, not biological data."""

import json
from types import SimpleNamespace

from runtime import Ports, load_wiring, torch

# isort: split
import numpy as np
from held import SEEDS, assay, summarise
from score import report
from walk import ARM, LAYOUT, Field, Orders, asdict, rotation


class Echo:
    """Return only the clamp so that input validation runs but no responses exist."""

    def __init__(self, n):
        self.n = n
        self.bias = torch.zeros(1)

    def __call__(self, z, steps, clamp, **kwargs):
        return z.index_copy(0, *clamp), None, z


def main():
    p = Ports(load_wiring("left_orns+even"), 15.0)
    assays = [assay(Echo(len(p.typ)), p) for _ in SEEDS]
    assert not summarise(assays)["walk_gate"]
    for out in assays:
        for k in ("L", "R", "left_0.12", "left_0.75", "right_0.12", "right_0.75"):
            side = "left" if k.lower().startswith("l") else "right"
            out[k]["late"]["hz"]["DNa02_" + side] = 6
        for k in ("oral", "combined"):
            out[k]["late"]["hz"]["pump"] = 20
    verdict = summarise(assays)
    assert verdict["walk_gate"] and verdict["feeding_gate"]
    json.dumps(verdict, allow_nan=False)
    for out in assays:
        out["right_0.12"]["late"]["hz"]["DNa02_right"] = 0
    assert not summarise(assays)["walk_gate"]
    inputs, trials = {}, {}
    errors = []
    for i, s in enumerate(SEEDS):
        field_errors = []
        for layout, bearing in LAYOUT.items():
            obs = SimpleNamespace(
                yaw_rad=0.0,
                position_mm=(0.0, 0.0, 1.0),
                antenna_left_mm=(1.0, 0.2, 0.0),
                antenna_right_mm=(1.0, -0.2, 0.0),
            )
            field = Field(obs, 720 + i, layout)
            values = np.array(
                [[*odor, angle] for odor, angle in (field.observe(obs) for _ in range(50))]
            )
            if layout == "left":
                left = values
            if layout == "right":
                field_errors.append(np.abs(left - values[:, [1, 0, 2]] * [1.0, 1.0, -1.0]).max())
            for arm in ARM:
                active = arm == "active"
                xy = rotation(np.deg2rad(bearing)) @ [12 if active else 0, 0]
                order = asdict(Orders(eat=active))
                row = {
                    "xy": xy.tolist(),
                    "yaw": np.deg2rad(bearing) if active else 0.0,
                    "mouth": [0, 0, 0, 0],
                    "applied": order,
                    "pending": order,
                    "meal": active,
                    "pump_integral": 4 if active else 0,
                    "wet": True,
                    "wet_end": True,
                }
                trials[s, layout, arm] = {
                    "initial": {"yaw_rad": 0.0},
                    "rows": [row],
                    "target": field.target,
                }
                inputs[s, layout, arm] = {
                    k: float(arm != "blind") for k in ("orn_left", "orn_right")
                }
        errors.append(max(field_errors))
    assert max(errors) < 1e-9
    good = report(trials, inputs, True)
    assert good["success"]
    json.dumps(good, allow_nan=False)
    for s in SEEDS:
        trials[s, "right", "active"]["rows"][0]["yaw"] = 1.0
    assert not report(trials, inputs, True)["nav_pass"]
    print(
        "SYNTHETIC ONLY: echo fails, fixture passes, missing mirror fails; max field discrepancies",
        errors,
    )


if __name__ == "__main__":
    main()
