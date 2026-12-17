"""Measured resting firing bindings and FastBrain stimulus isolation."""

import numpy as np
import pandas as pd
import pytest

from fly_reembodiment.brain.fast import REFRACTORY_STEPS, FastBrain
from fly_reembodiment.parts import RestingFiring
from fly_reembodiment.pipeline import ledger


def tiny_brain(tmp_path, monkeypatch):
    monkeypatch.setenv("FLY_BRAIN_SLOTS", "0")
    ids = ["left", "right", "other"]
    return FastBrain.from_signed_counts(
        tmp_path,
        ids,
        ids,
        np.array([0]),
        np.array([2]),
        np.array([0.0]),
        {"kind": "synthetic"},
        seed=123,
    )


def test_resting_config_uses_canonical_type_and_keeps_source():
    table = pd.DataFrame(
        {"cell_type": ["CB0257", "CB0257", "other"]}, index=["left", "right", "other"]
    )
    entry = {"type": "CB0257", "hz": 6, "source": "Fig. 4e"}
    parts = RestingFiring.from_config([entry], table)
    assert parts[0].ids == ("left", "right")
    record = ledger(parts)[0]
    assert record["part"] == "resting_firing"
    assert record["kind"] == "measured" and record["source"] == "Fig. 4e"
    assert "6 Hz per cell" in record["what"]
    assert RestingFiring.from_config([], None) == []
    assert RestingFiring.from_config([entry | {"hz": 0}], table) == []
    with pytest.raises(TypeError, match="must be a list"):
        RestingFiring.from_config(entry, table)
    for invalid in (
        [entry, entry],
        [entry | {"hz": -1}],
        [entry | {"hz": True}],
        [entry | {"type": "unknown"}],
        [entry | {"source": ""}],
    ):
        with pytest.raises(ValueError, match="resting_firing"):
            RestingFiring.from_config(invalid, table)


def test_resting_firing_does_not_reseed_sensory_input_and_replays(tmp_path, monkeypatch):
    brain = tiny_brain(tmp_path, monkeypatch)
    brain.watch_spike_times(brain.neuron_ids)
    initial = brain.get_state()
    brain.step(1.0, {"other": 200.0})
    original = brain.last_spike_times_s["other"]

    brain.set_state(initial)
    RestingFiring("CB0257", 6.0, "Fig. 4e", ("left", "right")).attach(brain, None)
    checkpoint = brain.get_state()
    brain.step(1.0, {"other": 200.0})
    observed = brain.last_spike_times_s.copy()
    assert observed["other"] == original
    assert observed["left"] and observed["right"] and observed["left"] != observed["right"]
    brain.set_state(checkpoint)
    brain.step(1.0, {"other": 200.0})
    assert brain.last_spike_times_s == observed
    brain.reset(seed=123)
    brain.step(1.0, {"other": 200.0})
    assert brain.last_spike_times_s == observed


@pytest.mark.parametrize("hz", [2, 6, 10])
def test_isolated_rate_matches_refractory_corrected_poisson_drive(hz, tmp_path, monkeypatch):
    brain = tiny_brain(tmp_path, monkeypatch)
    brain.add_resting_firing(["left", "right"], hz)
    brain.watch_spike_times(["left", "right"])
    n_windows, duration = 400, 2.0
    counts = np.zeros(3, dtype=int)
    for seed in range(n_windows):
        brain.reset(seed=seed)
        brain.step(duration, {})
        counts += brain.last_all_counts
        for spikes in brain.last_spike_times_s.values():
            assert all(np.diff(spikes) >= (REFRACTORY_STEPS + 0.999) * brain.dt_s)
    assert counts[2] == 0
    assert counts[:2] / (n_windows * duration) == pytest.approx([hz, hz], rel=0.05)
