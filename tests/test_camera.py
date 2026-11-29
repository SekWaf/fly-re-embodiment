"""The watching-video camera: smoothing, framing and the chase path (pure math)."""

import math

import numpy as np

from fly_reembodiment import camera


def test_smooth_damp_converges_without_overshoot():
    value, velocity = 0.0, 0.0
    peak = 0.0
    for _ in range(400):
        value, velocity = camera.smooth_damp(value, velocity, 10.0, 0.5, 0.02, 1000.0)
        peak = max(peak, value)
    assert abs(value - 10.0) < 1e-2
    assert peak <= 10.0 + 1e-9


def test_smooth_damp_respects_speed_limit():
    value, velocity = 0.0, 0.0
    for _ in range(50):
        new, velocity = camera.smooth_damp(value, velocity, 100.0, 0.5, 0.02, 5.0)
        assert new - value <= 5.0 * 0.02 * 1.05 + 1e-9
        value = new


def test_smooth_damp_barely_depends_on_step_size():
    def run(dt):
        v, vel = 0.0, 0.0
        for _ in range(round(1.0 / dt)):
            v, vel = camera.smooth_damp(v, vel, 1.0, 0.5, dt, 1e3)
        return v

    assert abs(run(0.01) - run(0.04)) < 0.02


def test_wrap_deg():
    assert camera.wrap_deg(190.0) == -170.0
    assert camera.wrap_deg(-190.0) == 170.0
    assert camera.wrap_deg(30.0) == 30.0


def test_framing_widens_with_span_and_is_clamped():
    near = camera.framing_distance(6.0, -36.0, 45.0)
    mid = camera.framing_distance(20.0, -36.0, 45.0)
    far = camera.framing_distance(500.0, -36.0, 45.0)
    assert near <= mid < far
    assert near == 8.0 and far == 34.0


def _walk(seconds=12.0, dt=0.02, sway=0.25, food=None, settle_from=None, ahead=28.0):
    """A fly walking +x at 4 mm/s with body sway; the food is ``ahead`` mm in front of it
    (or fixed at ``food``)."""
    times = np.arange(0.0, seconds, dt)
    x = 4.0 * times
    y = sway * np.sin(2 * math.pi * 9.0 * times)  # fast body sway, mm
    fly = np.stack([x, y], axis=1)
    foods = np.stack([x + ahead, 0 * x], axis=1) if food is None else np.tile(food, (len(x), 1))
    settled = np.zeros(len(times), bool)
    if settle_from is not None:
        settled[times >= settle_from] = True
    return times, fly, foods, settled


def test_path_keeps_fly_and_food_in_frame():
    times, fly, foods, settled = _walk()
    for style in camera.STYLES.values():
        path = camera.camera_path(times, fly, foods, settled, style)
        for i in range(0, len(times), 10):
            cam = (
                path["lookat"][i],
                path["distance"][i],
                path["azimuth"][i],
                path["elevation"][i],
                45.0,
                1.6,
            )
            for p in ((*fly[i], 0.4), (*foods[i], 0.0)):
                x, y, depth = camera.project(np.array(p), *cam)
                assert depth > 0
                assert abs(x) < 0.97 and abs(y) < 0.97, (style.name, times[i], x, y)


def test_path_ignores_body_sway():
    times, fly, foods, settled = _walk(sway=0.4)
    path = camera.camera_path(times, fly, foods, settled, camera.CHASE)
    # The look-at point is the fly's slow path (4 mm/s forward) with the 9 Hz sway gone.
    sway_out = np.abs(path["lookat"][100:, 1]).max()
    assert sway_out < 0.1
    assert np.abs(np.diff(path["azimuth"][50:])).max() < 0.2  # degrees per 20 ms step


def test_turn_speed_is_limited_when_target_food_switches():
    times = np.arange(0.0, 16.0, 0.02)
    fly = np.zeros((len(times), 2))
    foods = np.tile(np.array([20.0, 0.0]), (len(times), 1))
    foods[times >= 4.0] = (-20.0, 0.0)  # the next food is right behind: a 180 degree turn
    settled = np.zeros(len(times), bool)
    style = camera.CHASE
    path = camera.camera_path(times, fly, foods, settled, style)
    step = np.abs(np.diff(path["azimuth"])) / 0.02
    assert step.max() <= style.turn_speed * 1.1
    assert abs(camera.wrap_deg(path["azimuth"][-1] - 180.0)) < 2.0  # it got round
    zoom = np.abs(np.diff(path["distance"])) / 0.02
    assert zoom.max() <= style.zoom_speed * 6.0 * 1.1


def test_settling_zooms_in_and_intro_starts_wide_and_overhead():
    times, fly, foods, settled = _walk(food=(8.0, 0.0), settle_from=6.0)
    fly[:] = fly[0]  # standing next to the food
    plain = camera.camera_path(times, fly, foods, np.zeros_like(settled), camera.CHASE)
    path = camera.camera_path(times, fly, foods, settled, camera.CHASE)
    assert path["distance"][-1] < plain["distance"][-1]
    intro = camera.camera_path(times, fly, foods, np.zeros_like(settled), camera.CHASE_INTRO)
    assert intro["elevation"][0] < -60.0 and intro["distance"][0] > plain["distance"][0]
    assert abs(intro["elevation"][-1] - camera.CHASE.elevation) < 1.0
    assert np.abs(np.diff(intro["elevation"])).max() / 0.02 <= 30.0 * 1.1


def test_bearing_is_held_when_standing_on_the_food():
    times = np.arange(0.0, 6.0, 0.02)
    fly = np.tile(np.array([10.0, 0.0]), (len(times), 1))
    foods = np.tile(np.array([10.0, 0.0]), (len(times), 1))
    foods[0] = (20.0, 0.0)
    foods[1:] = fly[1:] + np.array([0.3, 0.8])  # noisy, almost on top of the fly
    path = camera.camera_path(times, fly, foods, np.ones(len(times), bool), camera.CHASE)
    assert np.ptp(path["azimuth"][200:]) < 1.0


def test_sample_path_interpolates():
    times = np.array([0.0, 1.0])
    path = {
        "lookat": np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]),
        "distance": np.array([10.0, 20.0]),
        "azimuth": np.array([0.0, 90.0]),
        "elevation": np.array([-30.0, -60.0]),
    }
    lookat, distance, azimuth, elevation = camera.sample_path(path, times, 0.25)
    assert np.allclose(lookat, [0.5, 0.0, 0.0])
    assert (distance, azimuth, elevation) == (12.5, 22.5, -37.5)
    assert camera.sample_path(path, times, 9.0)[1] == 20.0


def test_settle_flags_bridges_flicker_and_ignores_blips():
    flags = np.zeros(400, bool)
    flags[100:200:2] = True  # grooming on every other window
    flags[300] = True  # a single blip
    calm = camera.settle_flags(flags, 0.02)
    assert calm[120:180].all()
    assert not calm[300] and not calm[:60].any() and not calm[250:].any()


def test_camera_turns_to_next_food_while_eating():
    times = np.arange(0.0, 10.0, 0.02)
    fly = np.zeros((len(times), 2))
    foods = np.tile(np.array([0.5, 0.0]), (len(times), 1))
    foods[times >= 5.0] = (0.0, 20.0)  # next food, 90 degrees away
    settled = (times >= 4.0) & (times < 5.0)  # eating just before the switch
    path = camera.camera_path(times, fly, foods, settled, camera.CHASE)
    plain = camera.camera_path(times, fly, foods, np.zeros_like(settled), camera.CHASE)
    i = int(5.0 / 0.02)
    assert (
        abs(camera.wrap_deg(path["azimuth"][i] - 90.0))
        < abs(camera.wrap_deg(plain["azimuth"][i] - 90.0)) - 20.0
    )


def test_video_or_stills_never_open_a_live_window():
    import importlib.util
    from argparse import Namespace
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "watch_fly", Path(__file__).resolve().parents[1] / "scripts" / "watch_fly.py"
    )
    watch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(watch)
    look = {"preview": None, "video": None, "after": False}
    assert watch.wants_live_window(Namespace(**look))
    assert not watch.wants_live_window(Namespace(**(look | {"video": Path("a.mp4")})))
    assert not watch.wants_live_window(Namespace(**(look | {"preview": Path("stills")})))
    assert not watch.wants_live_window(Namespace(**(look | {"after": True})))


def test_settle_flags_keeps_the_length_of_runs_shorter_than_its_window():
    import numpy as np

    from fly_reembodiment.camera import settle_flags

    short = np.zeros(38, bool)
    short[18:38] = True
    assert settle_flags(short, 0.02).shape == (38,)
    long = np.zeros(400, bool)
    long[100:140] = True
    old = np.convolve(long.astype(float), np.ones(60) / 60, mode="same") >= 0.2
    assert np.array_equal(settle_flags(long, 0.02), old)


def test_fly_stays_in_frame_when_its_food_is_far_away():
    """Walking away from a food 60-120 mm off: the widest view cannot hold both, so the
    camera keeps the fly (runs/find-food videos lost it under the title card)."""
    times = np.arange(0.0, 10.0, 0.02)
    fly = np.stack([-6.0 * times, 0.5 * np.sin(times)], axis=1)
    foods = np.tile([60.0, 0.0], (len(times), 1))
    settled = np.zeros(len(times), bool)
    for style in camera.STYLES.values():
        path = camera.camera_path(times, fly, foods, settled, style)
        for i in range(250, len(times), 25):  # after the intro and the zoom-out
            cam = (
                path["lookat"][i],
                path["distance"][i],
                path["azimuth"][i],
                path["elevation"][i],
                45.0,
                1.6,
            )
            x, y, depth = camera.project(np.array((*fly[i], 0.4)), *cam)
            assert depth > 0 and abs(x) < 0.7 and abs(y) < 0.7, (style.name, times[i], x, y)
