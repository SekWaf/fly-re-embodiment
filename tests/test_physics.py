import math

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
def test_flygym_body_applies_spawn_yaw_before_sensing():
    from fly_reembodiment.physics import FlyGymBody

    with FlyGymBody(render=False, spawn_yaw_deg=-120) as body:
        obs = body.observe()
        assert obs.time_s == 0.0
        assert math.degrees(obs.yaw_rad) == pytest.approx(-120, abs=0.1)


@pytest.mark.integration
def test_reflected_strides_can_turn_with_little_translation():
    from fly_reembodiment.physics import FlyGymBody
    from fly_reembodiment.stride_geometry import fit_reflected_strides

    with FlyGymBody() as calibration:
        curves = fit_reflected_strides(calibration)
    with FlyGymBody(seed=1700, reflected_stride_curves=curves) as body:
        body.advance(0.45, (0.43, 0.43))
        beginning = body.observe()
        body.advance(0.75, (-0.43, 0.43))
        end = body.observe()
    assert math.degrees(math.remainder(end.yaw_rad - beginning.yaw_rad, math.tau)) > 70
    assert math.dist(beginning.position_mm[:2], end.position_mm[:2]) < 2.0
    assert end.upright_cosine > 0.95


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
