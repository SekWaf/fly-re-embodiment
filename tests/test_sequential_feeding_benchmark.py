import importlib
import math
from pathlib import Path

import pytest


@pytest.fixture
def sequence(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    scorer = importlib.import_module("brain_food_benchmark").serving_times
    config = {
        "coupling_s": 0.02,
        "eat_s": 0.4,
        "food_meals_per_patch": 1,
        "foods_mm": [[10, 0], [20, 0]],
    }
    rows = [
        {
            "food_index": int(i >= 20),
            "food_mm": config["foods_mm"][int(i >= 20)],
            "food_remaining_fraction": float(i < 41),
            "food_patches_finished": int(i >= 20) + int(i >= 41),
            "eating": i < 41 and i != 20,
            "feet_on_food": [],
            "labellum_on_food": False,
        }
        for i in range(45)
    ]
    return scorer, config, rows


def test_scoring_requires_a_separate_completed_bout_at_each_serving(sequence):
    score, config, rows = sequence
    assert score(rows[:40], config, [0.0]) == ([0.4, None], [0, 1])
    finished, balances = score(rows, config, [0.0, 0.42])
    assert finished == pytest.approx([0.4, 0.82])
    assert balances == [0, 0]


@pytest.mark.parametrize(
    ("sample", "field", "value"),
    [(19, "food_index", 1), (20, "food_mm", [10, 0]), (41, "eating", True)],
)
def test_scoring_rejects_inconsistent_patch_or_contact_state(sequence, sample, field, value):
    score, config, rows = sequence
    rows[sample][field] = value
    with pytest.raises(ValueError, match=f"at sample {sample}"):
        score(rows, config, [0.0, 0.42])


def test_native_audit_rejects_an_externally_forced_stop(sequence):
    benchmark = importlib.import_module("brain_food_benchmark")
    signal = {"forward": 0.4, "turn_delta": [0, 0], "proboscis": 0.6, "eat": True}
    row = {
        "neural_motor": signal,
        "drive": [0.0, 0.0],
        "decided_drive": [0.4, 0.4],
        "proboscis_extension": 0.6,
        "eating": True,
        "labellum_on_food": True,
        "spike_counts": {"pump": 1},
    }
    config = {"reflected_stride_turns": True, "coupling_s": 0.02}
    pump = {"ids": ["pump"], "window_s": 0.2, "threshold": 1}
    benchmark.audit_neural_motor([row], config, pump)
    with pytest.raises(ValueError, match="disagrees with the neural readout"):
        benchmark.audit_neural_motor([row | {"decided_drive": [0.0, 0.0]}], config, pump)
    with pytest.raises(ValueError, match="disagrees with the neural readout"):
        benchmark.audit_neural_motor([row | {"spike_counts": {"pump": 0}}], config, pump)


def test_native_audit_rejects_same_window_feeding_commands(sequence):
    benchmark = importlib.import_module("brain_food_benchmark")
    config = {
        "native_motor_timing": "next_window", "reflected_stride_turns": True, "coupling_s": 0.02,
        "neural_neck_pitch": True, "native_labellar_abduction": True,
    }
    signals = {
        "forward": 0.0, "turn_delta": [0.0, 0.0], "proboscis": 0.6, "eat": False,
        "neck_pitch_rad": 0.15, "labellar_abduction": [0.0, 0.3],
    }
    row = {
        "neural_motor": signals, "drive": [0.0, 0.0], "decided_drive": [0.0, 0.0],
        "proboscis_extension": 0.0, "applied_neck_pitch_rad": 0.0,
        "labella": {"motor_activation": [0.0, 0.0]}, "eating": False, "spike_counts": {"pump": 0},
    }
    following = row | {"proboscis_extension": 0.6, "applied_neck_pitch_rad": 0.15,
                       "labella": {"motor_activation": [0.0, 0.3]}}
    pump = {"ids": ["pump"], "window_s": 0.2, "threshold": 1}
    benchmark.audit_neural_motor([row, following], config, pump)
    with pytest.raises(ValueError, match="at sample 0"):
        benchmark.audit_neural_motor([following], config, pump)


def test_stationary_curve_audit_checks_neural_turn_source_and_applied_drive(sequence):
    benchmark = importlib.import_module("brain_food_benchmark")
    motor = importlib.import_module("fly_reembodiment.motor")
    context = importlib.import_module("fly_reembodiment.pipeline").ReadoutContext
    ids = {"DNa01": {"left": ["l1"], "right": ["r1"]}, "DNa02": {"left": ["l2"], "right": ["r2"]}}
    steering_ids = {"left": ["l1", "l2"], "right": ["r1", "r2"]}
    binding = {"motor_ids": ids, "steering_ids": steering_ids}
    curve = {"yaw_deg_s": [0, 199], "drive_difference": [0, 1.6]}
    config = {"reflected_stride_turns": True, "coupling_s": 0.02, "max_reverse": 0.4,
              "native_stationary_yaw_curve": curve}
    counts = {"l1": 0, "r1": 0, "l2": 2, "r2": 0, "pump": 0}
    readout = motor.MeasuredSteeringReadout(steering_ids, ids)
    signals = readout.read({cell: n / 0.02 for cell, n in counts.items()}, context(0.0, 0.02, False, counts))
    delta = signals["turn_delta"]
    drive = motor.reflected_turn_drive(0, delta, preserve_forward=True, stationary_yaw_curve=curve)
    pivot = {"neural_motor": {"forward": 0, "turn_delta": list(delta), "proboscis": 0, "eat": False},
             "spike_counts": counts, "proboscis_extension": 0, "drive": [0, 0], "decided_drive": list(drive),
             "labellum_on_food": False, "eating": False}
    pump = {"ids": ["pump"], "window_s": 0.2, "threshold": 1}
    benchmark.audit_neural_motor([pivot], config, pump, binding)
    with pytest.raises(ValueError, match="Native yaw request disagrees"):
        benchmark.audit_neural_motor([pivot | {"spike_counts": counts | {"l2": 0}}], config, pump, binding)
    with pytest.raises(ValueError, match="disagrees with the neural readout"):
        benchmark.audit_neural_motor([pivot | {"decided_drive": [0, 0]}], config, pump, binding)
    disconnected = pivot | {"neural_motor": pivot["neural_motor"] | {"turn_delta": [0, 0]}, "decided_drive": [0, 0]}
    benchmark.audit_neural_motor([disconnected], config | {"benchmark_arm": "no-yaw"}, pump, binding)


def test_forward_curve_audit_checks_walking_spikes_and_keeps_state(sequence):
    benchmark = importlib.import_module("brain_food_benchmark")
    config = {
        "base_drive": 0.43, "coupling_s": 0.02, "reflected_stride_turns": True,
        "native_forward_curve": {"speed_mm_s": [0, 2, 4], "actuator_drive": [0, 0.15, 0.3]},
    }
    speed = {"ids": ["walking"]}
    pump = {"ids": ["pump"], "window_s": 0.2, "threshold": 1}
    dt = config["coupling_s"]
    blend = -math.expm1(-dt / 0.2)
    first_rate = blend / dt
    decay_rate = (1 - blend) * first_rate
    commands = [0.15 * 4 * config["base_drive"] * v / (2 * 0.3 * 25) for v in (first_rate, decay_rate)]
    reference = benchmark.WalkingCommandReadout.for_native(speed["ids"], config)
    context = benchmark.SimpleNamespace(dt=dt)
    rows = []
    drive = [0.0, 0.0]
    for count, command in zip((1, 0), commands, strict=True):
        measured = reference.read({"walking": count / dt}, context)["forward"]
        assert measured == pytest.approx(command)
        rows.append({
            "neural_motor": {"forward": measured, "turn_delta": [0, 0], "proboscis": 0, "eat": False},
            "spike_counts": {"walking": count, "pump": 0}, "proboscis_extension": 0,
            "drive": drive, "decided_drive": [measured, measured], "labellum_on_food": False, "eating": False,
        })
        drive = [measured, measured]
    benchmark.audit_neural_motor(rows, config, pump, speed=speed)
    with pytest.raises(ValueError, match="disagrees with the walking spikes at sample 1"):
        benchmark.audit_neural_motor(
            [rows[0], rows[1] | {"neural_motor": rows[1]["neural_motor"] | {"forward": 0}}],
            config, pump, speed=speed,
        )
    with pytest.raises(ValueError, match="Missing native walking readout"):
        benchmark.audit_neural_motor(rows, config, pump)


def test_native_feeding_counts_uninterrupted_neural_pumping(sequence):
    scorer = importlib.import_module("find_food_test").verified_meal_times
    settings = {
        "neural_control": True,
        "coupling_s": 0.02,
        "eat_s": 0.4,
        "food_radius_mm": 1.5,
        "proboscis_touch_height_mm": 0.06,
    }
    rows = [
        {
            "input_time_s": 0.02 * i,
            "food_index": 0,
            "eating": True,
            "labellum_on_food": True,
            "labellum_distance_mm": 0.0,
            "labellum_height_mm": 0.02,
            "neural_motor": {"eat": True},
        }
        for i in range(40)
    ]
    assert scorer(rows, settings) == [0.0, 0.4]
    rows[-1]["neural_motor"] = {"eat": False}
    assert scorer(rows, settings) == [0.0]
