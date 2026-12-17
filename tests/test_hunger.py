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


def test_sweet_gain_is_the_one_day_measurement_and_refuses_unmeasured_times():
    from fly_reembodiment.hunger import SWEET_RELEASE_GAIN, sweet_gain

    assert sweet_gain(0.0) == 1.0
    assert sweet_gain(24.0) == SWEET_RELEASE_GAIN == 4.5
    assert sweet_gain(48.0) == SWEET_RELEASE_GAIN
    for bad in (6.0, -1.0, float("nan")):
        with pytest.raises(ValueError):
            sweet_gain(bad)


def test_taste_hunger_scales_only_sweet_receptor_outputs():
    import numpy as np
    import pandas as pd

    from fly_reembodiment.hunger import apply_taste_hunger

    table = pd.DataFrame({"type": ["LB3b", "LgLG4", "LgLG1a", "MN9"]}, index=["a", "b", "c", "d"])

    class Brain:
        _index = {"a": 0, "b": 1, "c": 2, "d": 3}
        _pre = np.array([0, 1, 2, 3, 0])
        w = np.ones(5)

        def scale_weight_rows(self, rows, factors, *, label):
            self.w[rows] *= factors
            self.label = label

    brain = Brain()
    assert apply_taste_hunger(brain, table, 24.0) == 4.5
    assert brain.w.tolist() == [4.5, 4.5, 1.0, 1.0, 4.5]
    fed = Brain()
    fed.w = np.ones(5)
    assert apply_taste_hunger(fed, table, 0.0) == 1.0
    assert fed.w.tolist() == [1.0] * 5


def test_smell_hunger_scales_each_glomerulus_receptor_outputs_in_malecns():
    import numpy as np
    import pandas as pd

    from fly_reembodiment.hunger import apply_smell_hunger_malecns, gains

    table = pd.DataFrame(
        {"cell_type": ["ORN_DM1", "ORN_DM2", "ORN_DM4", "ORN_DM5", "ORN_VA3", "PN"]},
        index=list("abcdef"),
    )

    class Brain:
        _index = {k: i for i, k in enumerate("abcdef")}
        _pre = np.arange(6)
        w = np.ones(6)

        def scale_weight_rows(self, rows, factors, *, label):
            self.w[rows] *= factors

    brain = Brain()
    applied = apply_smell_hunger_malecns(brain, table, 24.0)
    g = gains(24.0)
    assert brain.w[:4].tolist() == pytest.approx([g["DM1"], g["DM2"], g["DM4"], g["DM5"]])
    assert brain.w[4:].tolist() == [1.0, 1.0]
    assert set(applied) == {"DM1", "DM2", "DM4", "DM5"}
