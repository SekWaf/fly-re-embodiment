import math
import tomllib
from pathlib import Path

import pytest

from fly_reembodiment.foraging import (
    BilateralOdorSteering,
    FoodPatch,
    odor_intensity,
    validate_food_config,
)

ROOT = Path(__file__).resolve().parents[1]


def test_odor_is_strongest_at_the_food_and_falls_with_distance():
    food = FoodPatch(3.0, -2.0)
    assert odor_intensity((3.0, -2.0, 0.5), food, 2.0) == pytest.approx(1.0)
    near = odor_intensity((4.0, -2.0, 0.0), food, 2.0)
    far = odor_intensity((9.0, -2.0, 0.0), food, 2.0)
    assert 1.0 > near > far > 0
    assert odor_intensity((2.0, -2.0, 0.0), food, 2.0) == pytest.approx(near)


def test_steering_turns_toward_the_stronger_side_and_is_straight_when_equal():
    dt = 0.02
    steer = BilateralOdorSteering()
    for _ in range(20):  # let the low-pass filter settle
        (left_drive, right_drive), contrast = steer.drive(0.51, 0.50, dt)
    assert contrast > 0 and left_drive < right_drive  # food on the left: turn left
    steer = BilateralOdorSteering()
    for _ in range(20):
        (left_drive, right_drive), _ = steer.drive(0.50, 0.51, dt)
    assert right_drive < left_drive
    steer = BilateralOdorSteering()
    assert steer.drive(0.5, 0.5, dt)[0] == (1.0, 1.0)


def test_steering_never_exceeds_the_reverse_limit():
    steer = BilateralOdorSteering(gain=1000.0, max_reverse=0.4)
    for _ in range(50):
        (left_drive, right_drive), _ = steer.drive(1.0, 0.1, 0.02)
    assert left_drive == pytest.approx(-0.4, abs=1e-6) and right_drive == 1.0
    steer.reset()
    assert steer.filtered == 0.0


@pytest.mark.parametrize(
    ("left", "right", "dt"),
    [(math.nan, 0.5, 0.02), (-0.1, 0.5, 0.02), (0.5, 0.5, 0.0)],
)
def test_steering_rejects_invalid_input(left, right, dt):
    with pytest.raises(ValueError):
        BilateralOdorSteering().drive(left, right, dt)


def test_food_config_is_valid_and_rejects_bad_values():
    config = tomllib.loads((ROOT / "configs/food.toml").read_text(encoding="utf-8"))
    assert len(validate_food_config(config)) == 3
    with pytest.raises(ValueError):
        validate_food_config(dict(config, foods_mm=[]))
    with pytest.raises(ValueError):
        validate_food_config(dict(config, coupling_s=0.00015))
    with pytest.raises(ValueError):
        validate_food_config(dict(config, reach_mm=0.0))


@pytest.mark.integration
def test_fly_walks_to_a_food_patch_ahead_and_to_the_left(tmp_path):
    from fly_reembodiment.foraging import run_food_seeking

    config = tomllib.loads((ROOT / "configs/food.toml").read_text(encoding="utf-8"))
    config.update(foods_mm=[[6.0, 2.5]], max_duration_s=2.0)
    metrics = run_food_seeking(config, tmp_path / "run")
    assert metrics["all_found"], metrics["found_events"]
    assert metrics["upright_fraction"] == 1.0
    assert metrics["neural_computation"] is False


class _StubBrain:
    """Synthetic stand-in for FlyWireBrain in unit tests only; not biological data."""

    def __init__(self, rates):
        self.rates = rates
        self.last_spike_counts = {}
        self.stimuli = []

    def step(self, duration_s, stimulus_rates_hz):
        self.stimuli.append(dict(stimulus_rates_hz))
        return dict(self.rates)


def _brain_steering(rates):
    from fly_reembodiment.foraging import BrainOdorSteering

    return BrainOdorSteering(
        _StubBrain(rates),
        input_ids={"left": ["1", "2"], "right": ["3"]},
        steering_ids={"left": ["10", "11"], "right": ["20", "21"]},
    )


def test_brain_steering_turns_toward_the_more_active_side_and_ignores_odor():
    steer = _brain_steering({"10": 60.0, "11": 10.0, "20": 0.0, "21": 0.0})
    for _ in range(20):
        (left_drive, right_drive), _ = steer.drive(0.2, 0.9, 0.02)  # odor stronger on the right
    assert left_drive < right_drive  # still turns left: only the neurons decide
    assert steer.steer_hz == [70.0, 0.0]
    steer = _brain_steering({"10": 0.0, "11": 0.0, "20": 0.0, "21": 0.0})
    assert steer.drive(0.5, 0.5, 0.02)[0] == (1.0, 1.0)


def test_brain_encoder_drives_each_antennas_neurons_log_compressed():
    steer = _brain_steering({"10": 0.0, "11": 0.0, "20": 0.0, "21": 0.0})
    steer.drive(1.0, 0.01, 0.02)
    stimulus = steer.brain.stimuli[-1]
    assert stimulus["1"] == stimulus["2"] == pytest.approx(150.0)
    assert stimulus["3"] == pytest.approx(50.0)
    assert steer.encode(0.0) == 0.0 and steer.encode(1e-4) == 0.0
