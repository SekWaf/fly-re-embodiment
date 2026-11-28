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
