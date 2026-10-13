import json
from dataclasses import replace

import pytest

from fly_reembodiment.interfaces import Observation


def test_decoder_cannot_turn_without_neural_activity_and_rejects_missing_ids():
    from fly_reembodiment.control import RateMotorDecoder

    decoder = RateMotorDecoder(left_ids=["11"], right_ids=["22"], scale_hz=100.0)
    assert decoder.decode({"11": 0.0, "22": 0.0}, 0.01).left == 0.0
    command = decoder.decode({"11": 100.0, "22": 20.0}, 0.01)
    assert command.left == 1.0
    assert command.right == 0.2
    with pytest.raises(ValueError):
        decoder.decode({"11": 10.0}, 0.01)


def test_encoder_uses_exact_ids_and_bounded_touch():
    from fly_reembodiment.control import TouchEncoder

    encoder = TouchEncoder(left_ids=["720575940604737708"], right_ids=["22"], rate_hz=150)
    obs = Observation(0.0, (0, 0, 0), 0.0, 1.0, touch_left=0.5)
    assert encoder.encode(obs) == {"720575940604737708": 75.0, "22": 0.0}
    with pytest.raises(ValueError):
        encoder.encode(replace(obs, touch_left=float("nan")))


def test_existing_run_directory_is_never_overwritten(tmp_path):
    from fly_reembodiment.recording import RunRecorder

    existing = tmp_path / "run"
    existing.mkdir()
    with pytest.raises(FileExistsError):
        RunRecorder(existing, {"mode": "baseline"})


def test_recorder_marks_incomplete_run_and_writes_strict_json(tmp_path):
    from fly_reembodiment.recording import RunRecorder

    path = tmp_path / "run"
    recorder = RunRecorder(path, {"mode": "baseline"})
    recorder.append({"time_s": 0.01, "rates_hz": {}, "drive": [1, 1]})
    with pytest.raises(ValueError):
        recorder.append({"bad": float("nan")})
    recorder.close()
    assert json.loads((path / "manifest.json").read_text())["status"] == "incomplete"
    assert len((path / "trace.jsonl").read_text().splitlines()) == 1


def test_grooming_gate_depends_only_on_dn_rates_and_retains_filter_state():
    from fly_reembodiment.control import GroomingDecoder

    decoder = GroomingDecoder(["11", "22"], threshold_hz=5, scale_hz=20, tau_s=0.05)
    assert decoder.decode({"11": 0, "22": 0}, 0.02).behavior == "hold"
    active = decoder.decode({"11": 100, "22": 0}, 0.02)
    assert active.behavior == "groom"
    assert 0 < active.groom_strength <= 1
    assert decoder.decode({"11": 0, "22": 0}, 0.02).groom_strength > 0
    with pytest.raises(ValueError):
        decoder.decode({"11": 100}, 0.02)


def test_virtual_touch_probe_reads_actual_body_position():
    from fly_reembodiment.control import AntennaProbe

    obs = Observation(0.2, (0, 0, 0), 0, 1, antenna_left_mm=(1, 0, 1))
    probe = AntennaProbe(center_mm=(1, 0, 1), radius_mm=0.5, onset_s=0.1, offset_s=0.5)
    assert probe.observe(obs).touch_left == 1
    assert probe.observe(replace(obs, antenna_left_mm=(2, 0, 1))).touch_left == 0
    assert probe.observe(replace(obs, time_s=0)).touch_left == 0


def test_unknown_experiment_mode_never_falls_back_to_baseline(tmp_path):
    from fly_reembodiment.experiment import validate_config

    with pytest.raises(ValueError, match="mode"):
        validate_config({"mode": "connectom_typo"})


def test_failed_metrics_write_cannot_mark_run_complete(tmp_path, monkeypatch):
    from fly_reembodiment import recording

    recorder = recording.RunRecorder(tmp_path / "run", {"mode": "baseline"})
    write = recording.write_json

    def fail_metrics(path, data):
        if path.name == "metrics.json":
            raise OSError("test injected disk failure")
        return write(path, data)

    monkeypatch.setattr(recording, "write_json", fail_metrics)
    with pytest.raises(OSError):
        recorder.finish({"success": True})
    recorder.close()
    manifest = json.loads((tmp_path / "run" / "manifest.json").read_text())
    assert manifest["status"] == "incomplete"


def test_source_fingerprint_changes_with_code_and_is_order_independent(tmp_path):
    from fly_reembodiment.recording import source_fingerprint

    a = tmp_path / "a.py"
    b = tmp_path / "b.py"
    a.write_text("a=1\n")
    b.write_text("b=2\n")
    first = source_fingerprint([a, b], tmp_path)
    assert first == source_fingerprint([b, a], tmp_path)
    a.write_text("a=2\n")
    assert source_fingerprint([a, b], tmp_path) != first


def test_missing_connectome_data_leaves_incomplete_receipt_without_body_fallback(tmp_path):
    import tomllib
    from pathlib import Path

    from fly_reembodiment.experiment import run_experiment

    root = Path(__file__).resolve().parents[1]
    config = tomllib.loads((root / "configs/grooming.toml").read_text())
    config["circuit"] = str(root / config["circuit"])
    config["video"] = False
    with pytest.raises(FileNotFoundError):
        run_experiment(config, tmp_path / "run", tmp_path / "missing-data")
    manifest = json.loads((tmp_path / "run" / "manifest.json").read_text())
    assert manifest["status"] == "incomplete"
    assert manifest["config"]["mode"] == "connectome"
    assert not (tmp_path / "run" / "body.mp4").exists()


def test_cli_full_brain_option_is_recorded_even_when_data_missing(tmp_path):
    from fly_reembodiment.cli import main

    with pytest.raises(FileNotFoundError):
        main(
            [
                "experiment",
                "--full-brain",
                "--no-video",
                "--dataset",
                str(tmp_path / "missing"),
                "--output",
                str(tmp_path / "run"),
            ]
        )
    manifest = json.loads((tmp_path / "run" / "manifest.json").read_text())
    assert manifest["config"]["full_brain"] is True
    assert manifest["config"]["neural_scope"] == "full_brain"
