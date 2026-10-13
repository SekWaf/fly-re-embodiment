"""Control-runner file safety; no network or neural data required."""

import json
import runpy
import sys
from pathlib import Path

import pytest


def test_existing_control_evidence_is_rejected_before_loading_dataset(tmp_path, monkeypatch):
    output = tmp_path / "evidence.json"
    output.write_text("original evidence")
    script = Path(__file__).resolve().parents[1] / "scripts/brain_controls.py"
    monkeypatch.setattr(
        sys, "argv", [str(script), "--output", str(output), "--dataset", str(tmp_path / "missing")]
    )
    with pytest.raises(FileExistsError):
        runpy.run_path(str(script), run_name="__main__")
    assert output.read_text() == "original evidence"


def test_failed_dataset_load_leaves_incomplete_receipt(tmp_path, monkeypatch):
    output = tmp_path / "new-evidence.json"
    script = Path(__file__).resolve().parents[1] / "scripts/brain_controls.py"
    monkeypatch.setattr(
        sys, "argv", [str(script), "--output", str(output), "--dataset", str(tmp_path / "missing")]
    )
    with pytest.raises(FileNotFoundError):
        runpy.run_path(str(script), run_name="__main__")
    assert output.exists(), "a failed run must preserve an incomplete receipt"
    assert json.loads(output.read_text())["status"] == "incomplete"
