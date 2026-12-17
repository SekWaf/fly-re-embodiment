import math

import numpy as np
import pytest

from fly_reembodiment.plume import PuffPlume, WindNavigator


def test_switching_emitter_preserves_existing_odor():
    plume = PuffPlume((0, 0), 0.0, seed=13)
    plume.warm_up(0.3, 0.02)
    before = plume.puffs.copy()
    concentration = plume.concentration((2, 0))
    wind = plume.wind_from_rad

    plume.move_source((-12.0, 1.0))

    np.testing.assert_array_equal(plume.puffs, before)
    assert concentration > 0 and plume.concentration((2, 0)) == concentration
    assert plume.wind_from_rad == wind
    plume.step(0.02)
    assert np.any(plume.puffs[:, 0] > 0)


def test_puffs_drift_downwind_and_smell_strongest_downwind_of_the_source():
    plume = PuffPlume((0.0, 0.0), wind_to_rad=math.pi, seed=3)  # blows toward -x
    plume.warm_up(1.5, 0.02)
    assert len(plume.puffs) > 10
    assert plume.puffs[:, 0].mean() < -5  # carried downwind
    downwind = plume.concentration((-5.0, 0.0))
    upwind = plume.concentration((5.0, 0.0))
    assert downwind > 0.01 and upwind < 1e-4  # below what the smell coding registers (1e-3)
    assert plume.upwind_rad == pytest.approx(0.0, abs=1e-12)
    again = PuffPlume((0.0, 0.0), wind_to_rad=math.pi, seed=3)
    again.warm_up(1.5, 0.02)
    assert again.concentration((-5.0, 0.0)) == pytest.approx(downwind)


def test_navigator_turns_upwind_in_odor_and_searches_after_it():
    nav = WindNavigator(upwind_rad=0.0, seed=0, turn_base=0.0, k_down_deg=0.0)
    heading = math.radians(60.0)  # 60 degrees left of upwind
    for _ in range(500):  # 10 s of odor, as in the paper's pulses
        heading += math.radians(nav.sample(1.0, heading))
    assert abs(math.degrees(heading)) < 5  # now facing upwind
    assert nav.on > 0.5 and nav.speed_mm_s > 6.0
    for _ in range(50):  # odor lost for 1 s
        nav.sample(0.0, heading)
    assert nav.off > 0.05 and nav.speed_mm_s < 6.0


def test_navigator_drive_turns_toward_its_target_and_needs_whole_samples():
    nav = WindNavigator(upwind_rad=0.0, seed=0, turn_base=0.0, k_down_deg=0.0)
    nav.on = 1.0  # already in odor
    (left, right), turn = nav.drive(1.0, math.radians(-45.0), 0.02)  # upwind is to the left
    assert turn > 0 and left < right
    with pytest.raises(ValueError, match="20 ms"):
        nav.drive(1.0, 0.0, 0.03)


def test_saccade_translator_turns_hard_keeps_big_errors_and_ignores_speed():
    def nav(**kw):
        n = WindNavigator(upwind_rad=0.0, seed=0, turn_base=0.0, k_down_deg=0.0, **kw)
        n.on = 0.0
        return n

    # A 120 deg error: the first rule clips it to 90 deg; the saccade rule keeps it and
    # turns with the full saccade drive pair (outer 1.0, inner 0).
    s = nav(translator="saccade", base_drive=0.43)
    s.target = math.radians(120.0)
    (left, right), turn = s.drive(0.0, 0.0, 0.02)
    assert (left, right) == pytest.approx((0.0, 1.0)) and turn == pytest.approx(1.0)
    assert math.degrees(s.target) == pytest.approx(120.0, abs=1.0)
    p = nav(base_drive=0.43)
    p.target = math.radians(120.0)
    p.drive(0.0, 0.0, 0.02)
    assert math.degrees(p.target) == pytest.approx(90.0, abs=1.0)
    # Turning to the right mirrors it; a weaker forward drive does not weaken a full saccade.
    s = nav(translator="saccade", base_drive=0.2)
    s.target = math.radians(-40.0)
    (left, right), turn = s.drive(0.0, 0.0, 0.02)
    assert (left, right) == pytest.approx((1.0, 0.0)) and turn == pytest.approx(-1.0)
    # No error: straight at the model's forward drive.
    s = nav(translator="saccade", base_drive=0.43, turn_sigma_deg=0.0)
    (left, right), turn = s.drive(0.0, 0.0, 0.02)
    assert left == pytest.approx(right) and turn == pytest.approx(0.0, abs=1e-9)
    with pytest.raises(ValueError, match="translator"):
        WindNavigator(upwind_rad=0.0, translator="wobble")


def test_new_puffs_start_at_the_source_and_wind_needs_20_ms_steps():
    plume = PuffPlume((0.0, 0.0), wind_to_rad=math.pi, seed=1, release_hz=500.0)
    plume.step(0.02)
    downwind = -plume.puffs[:, 0]  # wind blows toward -x
    assert len(plume.puffs) > 0 and downwind.max() <= plume.wind_mm_s * 0.02 + 0.2
    from fly_reembodiment.foraging import validate_food_config

    config = {
        "foods_mm": [[12.0, 6.0]],
        "coupling_s": 0.01,
        "max_duration_s": 1.0,
        "odor_length_mm": 2.0,
        "reach_mm": 1.3,
        "eat_s": 0.4,
        "contrast_tau_s": 0.08,
        "navigation": "wind",
        "wind_base_drive": 0.43,
    }
    with pytest.raises(ValueError, match="20 ms"):
        validate_food_config(config)


def test_wind_from_points_upwind_and_follows_the_crosswind():
    import math

    from fly_reembodiment.plume import PuffPlume

    plume = PuffPlume((10.0, 0.0), wind_to_rad=math.pi, meander_mm_s=0.0)
    assert math.isclose(plume.wind_from_rad, 0.0, abs_tol=1e-12)  # blows toward -x, from +x
    plume.meander = plume.wind_mm_s  # crosswind as strong as the wind
    assert math.isclose(abs(plume.wind_from_rad), math.pi / 4)
