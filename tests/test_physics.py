import numpy as np
import pytest


@pytest.mark.integration
def test_flygym_body_advances_real_physics_and_returns_finite_motion():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(seed=4, render=False) as body:
        before = body.observe()
        body.advance(0.1, (1.0, 1.0))
        after = body.observe()
        assert after.time_s == pytest.approx(0.1)
        assert np.isfinite(after.position_mm).all()
        assert np.linalg.norm(np.array(after.position_mm) - before.position_mm) > 0.01
        assert after.upright_cosine > 0.5


@pytest.mark.integration
def test_nonfinite_and_fractional_timestep_commands_rejected():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(render=False) as body:
        with pytest.raises(ValueError):
            body.advance(0.01, (float("nan"), 1.0))
        with pytest.raises(ValueError):
            body.advance(body.timestep * 1.5, (1.0, 1.0))
        assert body.observe().time_s == 0


@pytest.mark.integration
def test_grooming_proxy_changes_foreleg_joints_without_locomotion_drive():
    from fly_reembodiment.interfaces import MotorCommand
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(render=False) as body:
        before = np.array(body.foreleg_angles())
        body.advance_command(0.1, MotorCommand(behavior="groom", groom_strength=1.0))
        assert np.max(np.abs(np.array(body.foreleg_angles()) - before)) > 0.1
        assert body.observe().upright_cosine > 0.5
