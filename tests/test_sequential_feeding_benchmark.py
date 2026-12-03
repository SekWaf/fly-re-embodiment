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
