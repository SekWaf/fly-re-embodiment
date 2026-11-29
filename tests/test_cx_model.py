import math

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


def test_ring_default_is_noorman_optimal_excitation():
    ring = RingAttractor(8)
    assert ring.je == pytest.approx(4.0) and ring.ji < 0
