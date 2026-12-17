"""Fabricated numbers, no donor, environment, challenge input or result files."""

from runtime import HERE

# isort: split
from copy import deepcopy
from unittest.mock import patch

import challenge


def example(angles):
    t = [(angle, kind) for angle in angles for kind in ("air", "dynamic", "static")]
    t.extend((None, k) for k in ("left", "right", "equal", "footL", "footR", "oral", "both"))
    counts = {}
    for side, s in [("left", 1), ("right", -1)]:
        counts["orn_" + side] = [10 + (k != "air") + (k == side) for _, k in t]
        counts["mouth_" + side] = [int(k in ("oral", "both")) for _, k in t]
        counts["taste_" + side] = [int(k in ("both", "foot" + side[0].upper())) for _, k in t]
        counts["C_" + side] = [int((a or 0) * s > 0) for a, _ in t]
        counts["E_" + side] = [int((a or 0) * s < 0) for a, _ in t]
        counts["legs_" + side] = [1] * len(t)
    diff = [0 if not a or k == "air" else 6 if a > 0 else -6 for a, k in t]
    hz = {
        "yaw": [4 * x for x in diff],
        "DNa02_left": [10 + x for x in diff],
        "DNa02_right": [10] * len(t),
        "pump": [30 if k in ("oral", "both") else 1 for _, k in t],
    }
    return {"trials": t, "summary": [deepcopy({"counts": counts, "hz": hz}) for _ in range(4)]}


def main():
    assert HERE.name == "astra63"
    for magnitude in (60, 70, 80, 120):
        angles = (None, magnitude, -magnitude)
        with patch.object(challenge, "BEARINGS", angles):
            data = example(angles)
            result = challenge.gate(data)
            assert result["ok"] and result["fed"]
            for block in data["summary"]:
                block["hz"]["yaw"][7] = 0
                block["hz"]["pump"][0:] = [30] * len(data["trials"])
            result = challenge.gate(data)
            assert not result["ok"] and not result["fed"]
            data["summary"][0]["counts"]["C_left"][4] = 0
            try:
                challenge.gate(data)
            except ValueError as e:
                assert str(e) == "direction"
            else:
                raise AssertionError("bad input not detected")
    for dx, expected in ((0, 1), (0.019, 1), (0.021, 0), (0.1, 0)):
        rows = [{"xy": [dx * j, 0], "meal": j == 10} for j in range(11)]
        assert challenge.stopped_meal({"rows": rows}) == expected
    assert not challenge.positive(challenge.stats([0, 0, 0, 1]))
    assert challenge.positive(challenge.stats([1, 1, 1, 1]))
    print("Synthetic only: 4 paired sign/feeding/input fixtures and 4 displacement fixtures")


if __name__ == "__main__":
    main()
