import math

import pytest

from fly_reembodiment.cx_model import CxModel
from fly_reembodiment.plume_return import OdorContactReturn, PlumeReturn


@pytest.mark.parametrize("sign", [-1, 1])
def test_return_reverses_crosswind_recent_travel(sign):
    memory = PlumeReturn()
    heading = sign * math.pi / 2
    for _ in range(25):
        assert memory.step(0.02, heading, 0, 1, 0.6, 0.4) is None
    assert memory.step(0.02, heading, 0, 1, 0.05, 0.4) == pytest.approx(-heading)
    assert memory.step(0.02, heading, 0, 1, 0.6, 0.4) is None


def test_return_requires_a_previous_odor_encounter_and_expires():
    memory = PlumeReturn()
    heading = math.pi / 2
    for _ in range(250):
        assert memory.step(0.02, heading, 0, 1, 0, 0.4) is None
    for _ in range(25):
        memory.step(0.02, heading, 0, 1, 0.6, 0.4)
    assert memory.step(0.02, heading, 0, 1, 0.05, 0.4) == pytest.approx(-heading)
    for _ in range(101):
        goal = memory.step(0.02, heading, 0, 1, 0.05, 0.4)
    assert goal is None


def test_return_retries_when_the_loss_sample_has_too_little_crosswind_travel():
    memory = PlumeReturn()
    for _ in range(25):
        assert memory.step(0.02, 0, 0, 1, 0.6, 0.4) is None
    assert memory.step(0.02, math.pi / 2, 0, 1, 0.05, 0.4) is None
    assert memory.step(0.02, math.pi / 2, 0, 1, 0.05, 0.4) == pytest.approx(-math.pi / 2)


@pytest.mark.parametrize("reacquired", [False, True])
def test_return_clears_a_loss_after_the_track_ages_out_or_odor_returns(reacquired):
    memory = PlumeReturn()
    memory.step(0.02, 0, 0, 1, 0.6, 0.4)
    assert memory.step(0.02, 0, 0, 1, 0.05, 0.4) is None
    for _ in range(2 if reacquired else 26):
        assert memory.step(0.02, 0, 0, 1, 0.6 if reacquired else 0.05, 0.4) is None
    # A middle-band reading neither re-arms recovery nor counts as a fresh loss.
    assert memory.step(0.02, math.pi / 2, 0, 1, 0.2, 1) is None


def test_return_goal_only_changes_pfl_input_after_odor_loss():
    baseline = CxModel(seed=5, pfl2_drive=True)
    candidate = CxModel(seed=5, pfl2_drive=True, plume_return=True)
    crosswind = (-math.sqrt(0.5), math.sqrt(0.5))
    for _ in range(100):
        sample = (0.02, 0, *crosswind, 30)
        assert candidate.step(*sample, walking_drive=0.4) == baseline.step(*sample)
        assert candidate.last["cx_plume_return_deg"] is None
    for _ in range(50):
        sample = (0.02, 0, *crosswind, 0)
        rates = candidate.step(*sample, walking_drive=0.4)
        baseline_rates = baseline.step(*sample)
        if candidate.last["cx_plume_return_deg"] is not None:
            assert rates != baseline_rates
            assert candidate.pfl2_hz > baseline.pfl2_hz
            break
    else:
        pytest.fail("The sustained loss did not activate the return goal")


def test_odor_contact_return_uses_only_motion_after_sensing_odor():
    memory = OdorContactReturn()
    for _ in range(25):
        assert memory.step(0.02, math.pi / 2, 0, 1, 0, 0.4) is None
    assert memory.step(0.02, 0, 0, 1, 0.6, 0.4) is None
    assert memory.step(0.02, 0, 0, 1, 0.05, 0.4) is None
    turning_goal = memory.step(0.02, 0, 0, 1, 0.05, 0.4)
    assert abs(turning_goal) == pytest.approx(math.pi / 2)
    assert memory.step(0.02, math.pi, 0, 1, 0.05, 0) == pytest.approx(math.pi)
    assert memory.step(0.02, math.pi, 0, 1, 0.05, 0.4) is None
    assert memory.step(0.02, 0, 0, 1, 0.05, 0.4) is None


def test_odor_contact_return_ends_after_reacquisition_or_deadline():
    for reacquire in (False, True):
        memory = OdorContactReturn()
        assert memory.step(0.02, 0, 0, 1, 0.6, 0.4) is None
        assert memory.step(0.02, 0, 0, 1, 0.05, 0.8) is not None
        if reacquire:
            assert memory.step(0.02, 0, 0, 1, 0.6, 0.4) is None
        else:
            for _ in range(101):
                goal = memory.step(0.02, 0, 0, 1, 0.05, 0.8)
            assert goal is None


def test_cx_model_can_continue_without_saved_return_memory():
    model = CxModel(seed=5)
    del model.return_memory  # earlier checkpoints lack this field
    assert model.step(0.02, 0.0, 0.0, 0.0, 0.0) == CxModel(seed=5).step(0.02, 0.0, 0.0, 0.0, 0.0)
