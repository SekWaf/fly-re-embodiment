"""The compiled brain (brain/fast.py) must reproduce Brian2's spikes when nothing is random.

At 10,000 Hz the Poisson stimulus fires every 0.1 ms step in both engines, so the whole
network is deterministic and spike counts can be compared neuron by neuron.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
pytestmark = pytest.mark.skipif(
    not (DATASET / "2025_Connectivity_783.parquet").exists(), reason="connectome not cached"
)


def _subgraph():
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    con = pd.read_parquet(
        DATASET / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index"],
    )
    seeds = np.arange(2000, 2040)
    first = np.unique(con.Postsynaptic_Index[con.Presynaptic_Index.isin(seeds)].to_numpy())
    chosen = np.unique(np.r_[seeds, first[:1500]])
    return [ids[i] for i in chosen], [ids[i] for i in seeds], [ids[i] for i in first[1500:1520]]


def _counts(engine, members, forced, driven, seconds):
    brain = engine(DATASET, members, neuron_ids=members, seed=3)
    brain.set_drive_weight(driven, 2.0, label="test drive")
    stim = dict.fromkeys(forced, 10000.0) | dict.fromkeys(driven, 10000.0)
    out = []
    for _ in range(2):  # two windows: state, delay queue and refractoriness carry over
        brain.step(seconds, stim)
        out.append(np.array([brain.last_spike_counts[i] for i in members]))
    brain.step(seconds, {})  # input off: activity must decay identically
    out.append(np.array([brain.last_spike_counts[i] for i in members]))
    return np.stack(out)


def test_fast_engine_matches_brian2_spike_for_spike_without_randomness():
    from fly_reembodiment.brain import FlyWireBrain
    from fly_reembodiment.brain.fast import FastBrain

    members, forced, driven = _subgraph()
    driven = [d for d in driven if d in set(members) and d not in set(forced)]
    reference = _counts(FlyWireBrain, members, forced, driven, 0.02)
    fast = _counts(FastBrain, members, forced, driven, 0.02)
    assert reference.sum() > 1000  # the network is active, not trivially silent
    assert (reference.sum(0) > 0).sum() > len(forced) + 10  # beyond the forced neurons
    np.testing.assert_array_equal(fast, reference)


def test_saved_state_continues_exactly_with_random_input():
    """get_state/set_state (save-and-continue): after restoring, the same random Poisson
    input and the same spikes follow, window by window."""
    from fly_reembodiment.brain.fast import FastBrain

    members, forced, _ = _subgraph()
    brain = FastBrain(DATASET, members, neuron_ids=members, seed=5)
    stim = dict.fromkeys(forced, 300.0)  # random at this rate
    brain.step(0.02, stim)
    saved = brain.get_state()
    after = []
    for _ in range(3):
        brain.step(0.02, stim)
        after.append(brain.last_all_counts.copy())
    brain.step(0.05, stim)  # move on, then go back to the save point
    brain.set_state(saved)
    again = []
    for _ in range(3):
        brain.step(0.02, stim)
        again.append(brain.last_all_counts.copy())
    assert sum(a.sum() for a in after) > 100
    np.testing.assert_array_equal(np.stack(after), np.stack(again))
    brain.scale_all_weights(np.full(len(brain._w0), 1.01), label="different weights")
    with pytest.raises(ValueError, match="different weights"):
        brain.set_state(saved)


def test_short_term_depression_weakens_repeated_input_and_reset_clears_it():
    """set_depression: a fast-firing input drives its targets less; reset() removes it."""
    from fly_reembodiment.brain.fast import FastBrain

    members, forced, _ = _subgraph()
    brain = FastBrain(DATASET, members, neuron_ids=members, seed=4)
    others = [m for m in members if m not in set(forced)]

    def downstream():
        brain.step(0.05, dict.fromkeys(forced, 10000.0))  # deterministic input spikes
        return sum(brain.last_spike_counts[i] for i in others)

    plain = downstream()
    brain.reset(seed=4)
    brain.set_depression(forced, 0.5, 0.5, label="test")
    depressed = downstream()
    brain.reset(seed=4)
    again = downstream()
    assert plain > 100
    assert depressed < 0.8 * plain
    assert again == plain
