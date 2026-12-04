import importlib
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
