import importlib.util
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

pytest.importorskip("mujoco")
SPEC = importlib.util.spec_from_file_location(
    "watch_fly", Path(__file__).resolve().parents[1] / "scripts" / "watch_fly.py"
)
watch_fly = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(watch_fly)


def test_long_header_moves_its_last_lines_instead_of_being_cut():
    lines = [f"line {i}: " + "x" * 60 for i in range(10)]  # about 700 characters
    top, rest = watch_fly.split_overlay(lines)
    assert top + rest == lines
    assert len("\n".join(top)) < watch_fly.OVERLAY_CHARS
    assert rest and watch_fly.fit_overlay("\n".join(top)) == "\n".join(top)


def test_short_header_stays_whole():
    assert watch_fly.split_overlay(["a", "b"]) == (["a", "b"], [])


def test_finite_portion_overlay_uses_recorded_depletion():
    session = watch_fly.Session(
        "food",
        {"foods_mm": [[1, 0]], "coupling_s": 0.02, "max_duration_s": 30, "eat_s": 0.4},
        window=False,
    )
    session.rows = [
        {"food_remaining_fraction": 0.75, "food_patches_finished": 0, "eating": True},
        {"food_remaining_fraction": 0, "food_patches_finished": 1, "eating": False},
    ]
    assert session.what_now(0.0, 0)[:2] == ("EATING", "75% of this serving left")
    assert session.what_now(0.02, 1)[:2] == ("SUGAR FINISHED", "0% of the serving left")


def test_brain_replay_composites_eye_panel_above_its_two_eye_anchors(monkeypatch):
    session = watch_fly.Session(
        "food", {"foods_mm": [[1, 0]], "coupling_s": 0.02, "max_duration_s": 30}, window=False
    )
    session.layout = "brain"
    session.title = "Simulated fly searching for food, steered by its brain"
    session.eye_body = object()
    session.frame_times = [30.0]
    session.eye_cam_ids = [0, 1]
    session.data = SimpleNamespace(cam_xpos=np.array([[-0.5, 2.0, 0.0], [0.5, 2.0, 0.0]]))
    camera = watch_fly.mujoco.MjvGLCamera()
    camera.forward[:] = [0, 1, 0]
    camera.up[:] = [0, 0, 1]
    camera.frustum_bottom = -1
    camera.frustum_top = camera.frustum_near = 1

    def eye_panel(t, slot, screen):
        _, _, width, height = slot["rect"]
        return Image.new("RGB", (width, height), (22, 24, 30)), [(width / 4, 0), (3 * width / 4, 1)]

    monkeypatch.setattr(session, "eye_panel", eye_panel)
    scene = SimpleNamespace(camera=(camera, camera))
    overlay = session.replay_eye_overlay(0, scene, 1280, 720, 30)
    picture, (left, top), arrows = overlay
    assert top == 18
    assert [target for _, target, _ in arrows] == [(550, 360), (730, 360)]
    assert all(top + picture.height == tail[1] < target[1] for tail, target, _ in arrows)

    frame = session.compose_hud(np.zeros((720, 1280, 3), np.uint8), 0, overlay)
    assert tuple(frame[top, left]) == (22, 24, 30)
    assert session._hud_boxes[0][2] < left
    assert all(
        np.any(np.all(frame[250:355] == np.round(np.array(color) * 255), axis=2))
        for _, _, color in arrows
    )
