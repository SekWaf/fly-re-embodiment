import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from fly_reembodiment.pharynx import CibarialPump, PharyngealStretchSense, inlet_contacts_liquid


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


def test_liquid_inlet_requires_a_signed_opening_immersed_in_the_food():
    geometry = {"edges_mm": [[0, 0.01, 0.02], [0, -0.01, 0.02]], "lateral_axis": [0, 1, 0]}
    assert inlet_contacts_liquid(geometry, (0, 0), 1.0, 0.06)
    assert not inlet_contacts_liquid(geometry, (0, 0), 1.0, 0.01)
    assert not inlet_contacts_liquid(geometry, (2, 0), 1.0, 0.06)
    assert not inlet_contacts_liquid(geometry | {"edges_mm": geometry["edges_mm"][::-1]}, (0, 0), 1.0, 0.06)


def test_mixed_chamber_does_not_credit_the_previous_serving_to_the_current_one():
    pump = CibarialPump()
    pump.advance_for_serving(pump.fill_time_s / 2, fill_effort=1, empty_effort=0,
                            mouth_wet=True, serving=0)
    swallow = pump.advance_for_serving(pump.empty_time_s / 4, fill_effort=0, empty_effort=1,
                                      mouth_wet=True, serving=1)
    assert swallow == pytest.approx((0.25, 0.0))
    pump.advance_for_serving(pump.fill_time_s / 4, fill_effort=1, empty_effort=0,
                            mouth_wet=True, serving=1)
    swallow = pump.advance_for_serving(pump.empty_time_s / 2, fill_effort=0, empty_effort=1,
                                      mouth_wet=True, serving=1)
    assert swallow == pytest.approx((0.5, 0.25))
    assert pump.swallowed == pump.aspirated == 0.75


def test_pharyngeal_stretch_follows_chamber_volume_even_without_food():
    sensor = PharyngealStretchSense(("left", "right"), 60.0)
    pump = CibarialPump()

    def read():
        return sensor.stimulus(SimpleNamespace(extra={"cibarial_chamber_fraction": pump.chamber}))

    assert read() == {}
    pump.advance(pump.fill_time_s / 2, fill_effort=1, empty_effort=0, mouth_wet=False)
    assert read() == {"left": 30.0, "right": 30.0}
    assert pump.aspirated == 0.0
    pump.advance(pump.empty_time_s / 2, fill_effort=0, empty_effort=1, mouth_wet=False)
    assert read() == {}


def test_coactivation_does_not_force_a_pump_cycle():
    pump = CibarialPump()

    assert pump.advance(1.0, fill_effort=1, empty_effort=1, mouth_wet=True) == 0
    assert pump.chamber == pump.aspirated == 0


def test_timed_pump_starts_at_the_spike_and_carries_the_pulse():
    pump = CibarialPump()
    args = {"activation_s": 0.02, "empty_offsets_s": ()}
    pump.advance_spikes(0.02, fill_offsets_s=(0.015,), mouth_wet=True, **args)
    assert pump.aspirated == pytest.approx(0.005 / pump.fill_time_s)
    pump.advance_spikes(0.02, fill_offsets_s=(), mouth_wet=False, **args)
    assert pump.chamber == pytest.approx(0.02 / pump.fill_time_s)
    assert pump.liquid_in_chamber == pytest.approx(0.005 / pump.fill_time_s)


def test_timed_pump_does_not_reorder_simultaneous_spikes():
    pump = CibarialPump()
    pump.advance_spikes(0.02, fill_offsets_s=(0.01,), empty_offsets_s=(0.01,),
                        activation_s=0.02, mouth_wet=True)
    pump.advance_spikes(0.02, fill_offsets_s=(), empty_offsets_s=(), activation_s=0.02, mouth_wet=True)
    assert pump.chamber == pump.aspirated == pump.swallowed == 0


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


def test_physical_confirmation_requires_live_transport_and_both_matched_controls(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    transport = importlib.import_module("analyze_pharyngeal_transport")
    benchmark = importlib.import_module("brain_food_benchmark")
    seeds = list(benchmark.NATIVE_CONFIRMATION)
    settings = {
        f"{arm}-{seed}": {
            "neural_control": True,
            "connectome": "malecns-v1.0",
            "native_pharyngeal_transport": True,
            "food_meals_per_patch": 4,
        }
        for arm in benchmark.ARMS for seed in seeds
    }
    registration = tmp_path / "frozen.json"
    registration.write_text(json.dumps({
        "seeds": seeds, "endpoint": "eat-both", "minimum_active_meals": 9, "settings": settings,
    }), encoding="utf-8")
    registered = {
        "passed": True,
        "pending": {arm: [] for arm in benchmark.ARMS},
        "results": {
            arm: {seed: {"servings_finished_s": [5.0, 10.0]} for seed in seeds}
            for arm in benchmark.ARMS
        },
    }
    dry_second_serving = True
    physical_blind_wins = 0

    def audit(folder):
        arm, seed_label = folder.name.rsplit("-", 1)
        offset = int(seed_label) - seeds[0]
        physical = (arm == "active" and offset < 9) or (arm == "blind" and offset < physical_blind_wins)
        bouts = [
            {
                "serving": serving,
                "transport_verified": physical and not (
                    dry_second_serving and arm == "active" and offset == 0 and serving == 1
                ),
            }
            for serving in (0, 1) for _ in range(4)
        ]
        return {"bouts": bouts, "swallowed_by_serving": [1.0, 1.0] if physical else [0.0, 0.0]}

    monkeypatch.setattr(benchmark, "feeding_summary", lambda *_: registered)
    monkeypatch.setattr(transport, "audit_live", audit)
    report = transport.audit_confirmation_transport(registration, tmp_path)
    assert report["registered_benchmark_passed"] is True
    assert report["physically_verified_trials"]["active"] == 8
    assert report["passed"] is False

    dry_second_serving = False
    physical_blind_wins = 5
    report = transport.audit_confirmation_transport(registration, tmp_path)
    assert report["physically_verified_trials"]["active"] == 9
    assert report["physical_paired"]["blind"]["p_value"] == 0.0625
    assert report["passed"] is False

    physical_blind_wins = 0
    report = transport.audit_confirmation_transport(registration, tmp_path)
    assert report["passed"] is True

    for config in settings.values():
        config.update(native_labellar_surface_contact=True, native_labellar_inlet=True)
    registration.write_text(json.dumps({
        "seeds": seeds, "endpoint": "eat-both", "minimum_active_meals": 9, "settings": settings,
    }), encoding="utf-8")

    def physics_audit(folder, bouts):
        assert all(bout["transport_verified"] for bout in bouts)
        return {
            "interrupted_surface_windows_s": [5.0] if folder.name == f"active-{seeds[0]}" else [],
            "interrupted_inlet_fill_windows_s": [],
        }

    monkeypatch.setattr(transport, "audit_contact_physics", physics_audit)
    report = transport.audit_confirmation_transport(registration, tmp_path)
    assert report["physically_verified_trials"]["active"] == 8
    assert report["physical_outcomes"]["active"][seeds[0]]["contact_at_physics_cadence"] == {
        "interrupted_surface_windows_s": [5.0], "interrupted_inlet_fill_windows_s": [],
    }
    assert report["passed"] is False

    registered["results"]["no-yaw"].pop(seeds[-1])
    registered["pending"]["no-yaw"].append(seeds[-1])
    report = transport.audit_confirmation_transport(registration, tmp_path)
    assert "passed" not in report
