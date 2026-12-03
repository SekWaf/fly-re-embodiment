import importlib.util
from pathlib import Path

import pytest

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
