import pickle
from types import SimpleNamespace

import pandas as pd
import pytest

from fly_reembodiment import ascending
from fly_reembodiment.ascending import AscendingStateSense, match_ascending
from fly_reembodiment.pipeline import StepContext, merge_stimuli


def _table():
    rows = [
        ("r_avlp_l", "ascending", "AN", "AN_AVLP", "AN_AVLP_1", "left"),
        ("r_avlp_r", "ascending", "AN", "AN_AVLP", "AN_AVLP_1", "right"),
        ("r_gng_l", "ascending", "AN", "AN_GNG", "AN_GNG_7", "left"),
        ("r_gng_r", "sensory_ascending", "AN", "AN_GNG", "AN_GNG_8", "right"),
        ("r_wed_l", "ascending", "AN", "AN_GNG_WED", "AN_GNG_WED_1", "left"),
        ("r_wed_r", "ascending", "AN", "AN_WED_GNG", "AN_WED_GNG_2", "right"),
        ("r_prw_l", "ascending", "AN", "AN_GNG_PRW", "AN_GNG_PRW_1", "left"),
        ("r_sa", "sensory_ascending", "gustatory", "SA_x", "LgAG1", "left"),
        ("r_dn", "descending", "DN", "DNa02", "DNa02", "left"),
    ]
    return pd.DataFrame(
        rows,
        columns=["root_id", "super_class", "cell_class", "cell_sub_class", "cell_type", "side"],
    ).set_index("root_id")


def _ids():
    return match_ascending(_table())


def _ctx(x=0.0, y=0.0, yaw=0.0, dt=0.02, extra=None):
    obs = SimpleNamespace(position_mm=(x, y, 0.0), yaw_rad=yaw)
    return StepContext(t=0.0, dt=dt, obs=obs, body=None, food=None, extra=extra or {})


def test_matching_picks_groups_by_neuropil_and_side_and_skips_non_ans():
    m = _ids()
    assert m["rest"] == {"left": ["r_avlp_l"], "right": ["r_avlp_r"]}
    assert m["walk"] == {"left": ["r_gng_l"], "right": ["r_gng_r"]}
    assert m["turn"] == {"left": ["r_wed_l"], "right": ["r_wed_r"]}
    assert m["pe"]["left"] == ["r_prw_l"]
    everything = {i for g in m.values() for s in g.values() for i in s}
    assert "r_sa" not in everything and "r_dn" not in everything  # gustatory, descending


def test_resting_body_drives_rest_group_and_walking_body_the_walk_group():
    sense = AscendingStateSense(_ids(), active_hz=80.0, speed_tau_s=0.0)
    first = sense.stimulus(_ctx())  # no earlier position: resting
    assert first == {"r_avlp_l": 80.0, "r_avlp_r": 80.0}
    still = sense.stimulus(_ctx())
    assert set(still) == {"r_avlp_l", "r_avlp_r"} and not sense.walking
    moving = sense.stimulus(_ctx(x=0.2))  # 0.2 mm in 20 ms = 10 mm/s
    assert sense.walking and sense.speed_mm_s == pytest.approx(10.0)
    assert {"r_gng_l", "r_gng_r"} <= set(moving) and "r_avlp_l" not in moving


def test_turn_group_favours_the_side_of_the_turn_and_mirror_swaps_it():
    def run(mirror, yaw_step):
        s = AscendingStateSense(
            _ids(), 100.0, speed_tau_s=0.0, yaw_tau_s=0.0, yaw_scale_rad_s=1.0, turn_mirror=mirror
        )
        s.stimulus(_ctx())
        return s.stimulus(_ctx(x=0.2, yaw=yaw_step))

    left = run(False, 0.05)  # +2.5 rad/s: left turn (yaw counter-clockwise positive)
    assert left["r_wed_l"] > 50.0 > left["r_wed_r"]
    right = run(False, -0.05)
    assert right["r_wed_r"] > 50.0 > right["r_wed_l"]
    straight = run(False, 0.0)
    assert straight["r_wed_l"] == pytest.approx(50.0) and straight["r_wed_r"] == pytest.approx(50.0)
    mirrored = run(True, 0.05)
    assert mirrored["r_wed_r"] > mirrored["r_wed_l"]


def test_yaw_rate_wraps_around_pi():
    s = AscendingStateSense(_ids(), 100.0, speed_tau_s=0.0, yaw_tau_s=0.0)
    s.stimulus(_ctx(yaw=3.13))
    s.stimulus(_ctx(x=0.2, yaw=-3.13))  # crosses pi: +0.0232 rad, not -6.26
    assert s.yaw_rate == pytest.approx(0.0232 / 0.02, rel=1e-3)


def test_proboscis_group_needs_the_body_signal_and_is_off_otherwise():
    s = AscendingStateSense(_ids(), 100.0)
    assert "r_prw_l" not in s.stimulus(_ctx())
    assert s.stimulus(_ctx(extra={"proboscis_extended": True}))["r_prw_l"] == 100.0


def test_row_reset_pickle_and_provenance():
    s = AscendingStateSense(_ids(), 100.0, speed_tau_s=0.0)
    s.stimulus(_ctx())
    s.stimulus(_ctx(x=0.2))
    assert s.row()["an_walking"] is True
    restored = pickle.loads(pickle.dumps(s))
    assert restored.walking and restored.ids == s.ids
    s.reset()
    assert not s.walking and s.prev is None
    assert s.provenance.kind == "hand-made" and "Chen" in s.provenance.source


def test_validation_and_rates_merge_with_other_senses():
    with pytest.raises(ValueError, match="active_hz"):
        AscendingStateSense(_ids(), active_hz=0.0)
    with pytest.raises(ValueError, match="unknown ascending group"):
        AscendingStateSense({"fly": {"left": ["x"]}})
    with pytest.raises(ValueError, match="no neurons"):
        AscendingStateSense({"walk": {"left": [], "right": []}})
    s = AscendingStateSense(_ids(), 100.0)
    merged = merge_stimuli([("smell", {"orn": 5.0}), ("ascending_state", s.stimulus(_ctx()))])
    assert merged["orn"] == 5.0 and merged["r_avlp_l"] == 100.0


def test_plugs_into_the_loop_through_extra_parts_and_is_a_sense(monkeypatch):
    from fly_reembodiment.brain import antennal_lobe
    from fly_reembodiment.foraging import extra_parts

    monkeypatch.setattr(antennal_lobe, "load_annotations", lambda dataset: _table())
    config = {
        "extra_parts": ["fly_reembodiment.ascending:factory"],
        "ascending_state": {"groups": ["walk", "rest"]},
    }
    (part,) = extra_parts(config, None, {})
    assert not hasattr(part, "read") and part.name == "ascending_state"  # goes to the senses
    assert extra_parts({"extra_parts": ["fly_reembodiment.ascending:factory"]}, None, {}) == []


def test_factory_is_empty_without_the_key_and_rejects_unknown_keys(monkeypatch):
    from fly_reembodiment.brain import antennal_lobe

    assert ascending.factory({}, None, None) == []
    monkeypatch.setattr(antennal_lobe, "load_annotations", lambda dataset: _table())
    (built,) = ascending.factory({"ascending_state": {"active_hz": 60.0}}, None, None)
    assert built.active_hz == 60.0 and set(built.ids) == {"walk", "rest", "turn"}
    with pytest.raises(ValueError, match="unknown keys"):
        ascending.factory({"ascending_state": {"hz": 1}}, None, None)
    with pytest.raises(ValueError, match="unknown groups"):
        ascending.factory({"ascending_state": {"groups": ["fly"]}}, None, None)
