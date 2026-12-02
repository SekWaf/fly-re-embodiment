import math

import numpy as np
import pytest

from fly_reembodiment.cx_model import CxModel, RingAttractor, antenna_displacement


def wrap_deg(x):
    return math.degrees(math.atan2(math.sin(x), math.cos(x)))


def wind(bearing_deg):
    b = math.radians(bearing_deg)
    return math.cos(b + math.pi / 4), math.cos(b - math.pi / 4)  # senses.WindSense axes


@pytest.fixture(scope="module")
def model():
    return CxModel(seed=3)


def test_ring_holds_a_bump_and_turns_one_to_one_with_the_body(model):
    model.reset()
    p0 = model.ring.phase
    for _ in range(250):
        model.step(0.02, 0.0, 0.0, 0.0, 0.0)
    assert abs(wrap_deg(model.ring.phase - p0)) < 1.0 and model.ring.amplitude > 0.03
    model.reset()
    p0, yaw, worst = model.ring.phase, 0.0, 0.0
    for k in range(300):
        w = 2.0 * math.sin(2 * math.pi * k * 0.02 / 3)
        model.step(0.02, w, 0.0, 0.0, 0.0)
        yaw += w * 0.02
        worst = max(worst, abs(wrap_deg(model.ring.phase - p0 - yaw)))
    assert worst < 8.0


def test_wind_places_the_bump_with_slope_one_and_r1_follows_okubo(model):
    for b in (0, 60, 135, -100):
        model.reset()
        d = wind(b)
        for _ in range(150):
            model.step(0.02, 0.0, *d, 0.0)
        assert abs(wrap_deg(model.ring.phase - (model.offset - math.radians(b)))) < 5.0
    left, right = model.r1_rates(*wind(90))  # wind from the left
    assert left < model.r1_rest_hz < right  # own side suppresses, other side excites


def test_odor_gated_goal_turns_toward_the_wind_source(model):
    model.reset()
    d = wind(60)  # source to the left
    for _ in range(100):
        model.step(0.02, 0.0, *d, 12.0)
    left, right = model.step(0.02, 0.0, *d, 12.0)
    assert left > right + 3.0
    for _ in range(100):
        model.step(0.02, 0.0, *d, 0.0)
    left, right = model.step(0.02, 0.0, *d, 0.0)
    assert left == pytest.approx(right, abs=0.5)


def test_antenna_displacement_reads_push_minus_pull():
    rates = {("E", "left"): 40.0, ("C", "left"): 0.0, ("E", "right"): 0.0, ("C", "right"): 80.0}
    assert antenna_displacement(rates, 80.0) == pytest.approx((0.5, -1.0))


def test_pfl2_adds_bilateral_drive_when_facing_away_from_an_odor_goal():
    m = CxModel(seed=3, pfl2_drive=True)
    m.step(0.02, 0.0, *wind(180), 0.0)
    assert m.pfl2_hz == 0
    rates = {}
    for bearing in (0, -120, 120, 180):
        m.reset()
        for _ in range(100):
            m.step(0.02, 0.0, *wind(bearing), 12.0)
        rates[bearing] = m.pfl2_hz
    assert rates[0] < rates[120] < rates[180]
    assert rates[-120] == pytest.approx(rates[120], abs=0.1)


def test_ring_default_is_noorman_optimal_excitation():
    ring = RingAttractor(8)
    assert ring.je == pytest.approx(4.0) and ring.ji < 0


def test_search_standin_turns_more_and_slows_after_the_smell_is_lost():
    m = CxModel(seed=5, search_standin=True)
    d = wind(0)
    for _ in range(500):  # 10 s of odor
        m.step(0.02, 0.0, *d, 12.0)
    during = m.forward
    turns = 0
    for _ in range(150):  # 3 s after the odor stops
        m.step(0.02, 0.0, *d, 0.0)
        turns += m.last["cx_search_turn_deg"] != 0
    assert turns >= 5 and m.forward < during
    plain = CxModel(seed=5)
    assert plain.search is None and plain.forward == plain.base_drive


def test_search_accumulate_builds_a_lasting_target_and_a_bigger_pfl3_signal():
    """Turns add up to one target (published model); quick alternating 0.3 s goals cancel."""
    diffs = {}
    for mode in ("hold", "accumulate"):
        m = CxModel(seed=5, search_standin=True, search_mode=mode)
        d = wind(0)
        for _ in range(500):
            m.step(0.02, 0.0, *d, 12.0)
        diff, apart = [], []
        for _ in range(150):
            left, right = m.step(0.02, 0.0, *d, 0.0)
            diff.append(abs(left - right))
            if mode == "accumulate":
                e = math.radians(m.last["cx_search_target_deg"] - m.last["cx_phase_deg"])
                apart.append(abs(math.degrees(math.atan2(math.sin(e), math.cos(e)))))
        diffs[mode] = float(np.mean(diff))
    assert diffs["accumulate"] > 1.5 * diffs["hold"]
    assert max(apart) > 30  # the body did not turn, so the target drifted away from it
    with pytest.raises(ValueError):
        CxModel(search_mode="other")


def test_search_saccade_reports_the_target_error_and_blends_the_saccade_rule():
    from fly_reembodiment.foraging import blend_search_saccade

    m = CxModel(seed=5, search_standin=True, search_mode="saccade")
    plain = CxModel(seed=5, search_standin=True, search_mode="accumulate")
    d = wind(0)
    for _ in range(500):
        m.step(0.02, 0.0, *d, 12.0)
    errors = []
    for _ in range(150):
        m.step(0.02, 0.0, *d, 0.0)
        errors.append(abs(m.search_error_deg))
    assert max(errors) > 15
    # full error: outer legs at the rule's outer drive, inner at its inner drive
    assert blend_search_saccade((0.1, 0.1), 0.1, 40.0, 15.0, 1.0, 0.0) == (0.0, 1.0)
    assert blend_search_saccade((0.1, 0.1), 0.1, -40.0, 15.0, 1.0, 0.0) == (1.0, 0.0)
    assert blend_search_saccade((0.2, 0.3), 0.1, 0.0, 15.0, 1.0, 0.0) == (0.2, 0.3)
    assert plain.search_error_deg == 0.0


def test_search_pivot_takes_the_saccade_pair_relative_to_the_walking_drive():
    from fly_reembodiment.cx_model import CxInputs

    m = CxModel(seed=5, search_standin=True, search_mode="pivot", base_drive=0.43)
    d = wind(0)
    for _ in range(500):
        m.step(0.02, 0.0, *d, 12.0)
    for _ in range(50):
        m.step(0.02, 0.0, *d, 0.0)
    reader = CxInputs.__new__(CxInputs)
    reader.model, reader.jo_ids, reader.odor_ids = m, {}, []
    err, _deg, outer, inner = reader.read({}, None)["search_turn"]
    assert outer == pytest.approx(0.43 * m.search.saccade_outer)
    assert inner == pytest.approx(0.43 * m.search.saccade_inner)
    assert err == m.search_error_deg
