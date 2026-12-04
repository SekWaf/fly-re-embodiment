import importlib
import json
from pathlib import Path

import pytest

from fly_reembodiment.pharynx import CibarialPump


def test_wet_expansion_and_later_compression_transport_liquid():
    pump = CibarialPump()

    assert pump.advance(pump.fill_time_s, fill_effort=1, empty_effort=0, mouth_wet=True) == 0
    assert pump.chamber == pump.liquid_in_chamber == pump.aspirated == 1
    assert pump.advance(pump.empty_time_s, fill_effort=0, empty_effort=1, mouth_wet=False) == 1
    assert pump.chamber == pump.liquid_in_chamber == 0
    assert pump.swallowed == pump.aspirated


def test_dry_expansion_and_contact_without_expansion_supply_no_liquid():
    pump = CibarialPump()
    pump.advance(pump.fill_time_s, fill_effort=1, empty_effort=0, mouth_wet=False)

    assert pump.chamber == 1
    assert pump.advance(0.4, fill_effort=0, empty_effort=0, mouth_wet=True) == 0
    assert pump.advance(pump.empty_time_s, fill_effort=0, empty_effort=1, mouth_wet=True) == 0
    assert pump.aspirated == pump.swallowed == 0


def test_partially_wet_stroke_conserves_liquid():
    pump = CibarialPump()
    pump.advance(pump.fill_time_s / 2, fill_effort=1, empty_effort=0, mouth_wet=False)
    pump.advance(pump.fill_time_s / 2, fill_effort=1, empty_effort=0, mouth_wet=True)

    assert pump.advance(pump.empty_time_s / 2, fill_effort=0, empty_effort=1, mouth_wet=True) == 0.25
    assert pump.swallowed + pump.liquid_in_chamber == pump.aspirated == 0.5
    assert pump.chamber == 0.5


def test_coactivation_does_not_force_a_pump_cycle():
    pump = CibarialPump()

    assert pump.advance(1.0, fill_effort=1, empty_effort=1, mouth_wet=True) == 0
    assert pump.chamber == pump.aspirated == 0


def test_bad_effort_cannot_mutate_state():
    pump = CibarialPump()

    with pytest.raises(ValueError, match="muscle efforts"):
        pump.advance(0.02, fill_effort=float("nan"), empty_effort=0, mouth_wet=True)
    assert pump.chamber == pump.aspirated == 0


def test_recorded_spike_order_does_not_cross_a_contact_gap(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    spike_timing = importlib.import_module("analyze_pharyngeal_transport").spike_timing
    motor_types = ("MN12D", "MN11V", "MN11D")
    trace = [
        {"labellum_on_food": wet, "input_time_s": i * 0.02}
        for i, wet in enumerate((True, True, True, False, True, True))
    ]
    events = ({"MN12D": [2]}, {"MN11V": [4]}, {"MN12D": [3]}, {}, {"MN11D": [2]}, {"MN11D": [2]})
    motors = [
        {
            "input_time_s": i * 0.02,
            "duration_s": 0.02,
            "groups": {
                kind: {"spikes": [len(step.get(kind, ()))], "spike_offsets_ms": [step.get(kind, ())]}
                for kind in motor_types
            },
        }
        for i, step in enumerate(events)
    ]
    timing = spike_timing(trace, motors)
    assert timing["spikes_between_wet_samples"] == dict.fromkeys(motor_types, 1)
    assert timing["shortest_fill_to_empty_delay_ms"] == {"MN11V": 22.0, "MN11D": None}


def test_live_timing_uses_end_geometry_and_preserves_serving_identity(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    spike_timing = importlib.import_module("analyze_pharyngeal_transport").spike_timing
    motor_types = ("MN12D", "MN11V", "MN11D")
    trace, motors = [], []
    cases = (
        (0, True, "MN12D"),
        (1, True, "MN11D"),
        (1, False, "MN12D"),
        (1, True, "MN11D"),
        (1, True, "MN12D"),
        (1, True, "MN11V"),
    )
    for i, (serving, wet, spiking) in enumerate(cases):
        trace.append({
            "input_time_s": i * 0.02,
            "food_index": serving,
            "labellum_on_food": True,
            "pharynx": {"mouth_wet": wet},
        })
        groups = {
            kind: {"spikes": [int(kind == spiking)], "spike_offsets_ms": [[2] if kind == spiking else []]}
            for kind in motor_types
        }
        motors.append({"input_time_s": i * 0.02, "duration_s": 0.02, "groups": groups})

    timing = spike_timing(trace, motors)
    assert timing["spikes_between_wet_samples"] == {"MN12D": 2, "MN11V": 1, "MN11D": 2}
    assert timing["shortest_fill_to_empty_delay_ms"] == {"MN11V": 20.0, "MN11D": None}


def test_transport_replay_uses_published_leading_motor_when_requested(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    replay = importlib.import_module("analyze_pharyngeal_transport").replay
    (tmp_path / "manifest.json").write_text('{"config": {}}', encoding="utf-8")
    traces, motors = [], []
    for i, spiking in enumerate((None, "MN12V_published", "MN11D", None)):
        traces.append({"input_time_s": i * 0.02, "labellum_on_food": True})
        groups = {}
        for kind in ("MN12D", "MN12V_published", "MN11V", "MN11D"):
            groups[kind] = {
                "spikes": [int(kind == spiking)],
                "spike_offsets_ms": [[2] if kind == spiking else []],
            }
        motors.append({"input_time_s": i * 0.02, "duration_s": 0.02, "groups": groups})
    for name, rows in (("trace", traces), ("pump-inputs", motors)):
        (tmp_path / f"{name}.jsonl").write_text(
            "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
        )

    assert replay(tmp_path)["swallowed_chambers"]["concurrent"] == 0
    leading = replay(tmp_path, include_published_leading=True)
    assert leading["swallowed_chambers"]["concurrent"] > 0
    assert leading["recorded_spike_timing"]["shortest_fill_to_empty_delay_ms"]["MN11D"] == 20
