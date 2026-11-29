import math

import pytest

from fly_reembodiment.hunger import RELEASE_GAIN, gains


def test_gains_start_at_one_and_plateau_at_the_measured_values():
    assert all(v == pytest.approx(1.0) for v in gains(0.0).values())
    late = gains(12.0)
    for glom, g in RELEASE_GAIN.items():
        assert late[glom] == pytest.approx(g, abs=0.01)
    two = gains(2.0)  # Root Fig 2D: most of the change by 2 h
    assert two["DM1"] == pytest.approx(1 + 0.76 * (1 - math.exp(-2 / 1.2)))
    assert two["DM5"] < 1.0 < two["DM4"]
    with pytest.raises(ValueError):
        gains(-1.0)
