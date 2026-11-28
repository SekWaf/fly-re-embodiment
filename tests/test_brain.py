"""SYNTHETIC FIXTURES: software-contract tests, never biological evidence."""

import json
from collections import Counter

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def synthetic_dataset(tmp_path):
    # Strong feed-forward chain chosen solely to exercise propagation and delay.
    pd.DataFrame({"root_id": ["101", "102", "103", "104"], "Completed": True}).to_csv(
        tmp_path / "2025_Completeness_783.csv", index=False
    )
    pd.DataFrame(
        {
            "Presynaptic_Index": [0, 1, 2, 0, 3],
            "Postsynaptic_Index": [1, 2, 3, 2, 1],
            "Excitatory x Connectivity": [400, 400, 400, 30, -2],
        }
    ).to_parquet(tmp_path / "2025_Connectivity_783.parquet", index=False)
    (tmp_path / "manifest.json").write_text(
        json.dumps({"kind": "synthetic_test_fixture", "connectome_version": "synthetic"})
    )
    return tmp_path


def make_brain(path, **kwargs):
    from fly_reembodiment.brain import FlyWireBrain

    return FlyWireBrain(
        path, readout_ids=["101", "102", "103", "104"], allow_synthetic=True, **kwargs
    )


def test_adapter_exists_and_rejects_unlabeled_synthetic_data(synthetic_dataset):
    import fly_reembodiment.brain as module

    assert hasattr(module, "FlyWireBrain"), "stateful brain adapter is not implemented"
    with pytest.raises(ValueError, match="synthetic"):
        module.FlyWireBrain(synthetic_dataset, readout_ids=["101"])


def test_split_calls_preserve_membrane_synapse_delay_refractory_and_rng(synthetic_dataset):
    split = make_brain(synthetic_dataset, seed=17)
    whole = make_brain(synthetic_dataset, seed=17)
    a = split.step(0.0131, {"101": 400.0})
    ac = split.last_spike_counts.copy()
    b = split.step(0.0869, {"101": 400.0})
    bc = split.last_spike_counts.copy()
    whole.step(0.1, {"101": 400.0})
    assert {k: ac[k] + bc[k] for k in ac} == whole.last_spike_counts
    np.testing.assert_array_equal(
        split.state_snapshot()["voltage_mV"], whole.state_snapshot()["voltage_mV"]
    )
    np.testing.assert_array_equal(
        split.state_snapshot()["synaptic_mV"], whole.state_snapshot()["synaptic_mV"]
    )
    assert split.time_s == pytest.approx(0.1)
    assert any(b[k] > 0 for k in ["102", "103", "104"])
    assert a["101"] == ac["101"] / 0.0131


def test_pending_delayed_spikes_survive_step_boundary(synthetic_dataset):
    brain = make_brain(synthetic_dataset, seed=2)
    # p=1 gives a known source spike at 0.1 ms; synaptic delay is 1.8 ms.
    brain.step(0.0002, {"101": 10000.0})
    assert brain.last_spike_counts["101"] == 1
    assert brain.last_spike_counts["102"] == 0
    brain.step(0.03, {})
    assert brain.last_spike_counts["102"] > 0


def test_reset_repeats_seed_and_clears_network_time(synthetic_dataset):
    brain = make_brain(synthetic_dataset, seed=12)
    first = brain.step(0.1, {"101": 250.0})
    brain.reset(seed=12)
    assert brain.time_s == 0.0
    assert brain.step(0.1, {"101": 250.0}) == first


def test_silencing_blocks_source_spikes_and_downstream_drive(synthetic_dataset):
    brain = make_brain(synthetic_dataset, seed=12)
    brain.silence(["101"])
    assert brain.step(0.1, {"101": 1000.0}) == dict.fromkeys(brain.readout_ids, 0.0)
    brain.reset(seed=12)
    assert brain.step(0.1, {"101": 1000.0})["103"] > 0


@pytest.mark.parametrize(
    "rates", [{"999": 100.0}, {101: 100.0}, {"101": -1}, {"101": float("nan")}, {"101": 10001.0}]
)
def test_invalid_stimuli_are_rejected_without_advancing_time(synthetic_dataset, rates):
    brain = make_brain(synthetic_dataset)
    with pytest.raises((ValueError, KeyError, TypeError)):
        brain.step(0.01, rates)
    assert brain.time_s == 0.0


def test_invalid_duration_or_missing_readout_is_strict(synthetic_dataset):
    from fly_reembodiment.brain import FlyWireBrain

    with pytest.raises(KeyError):
        FlyWireBrain(synthetic_dataset, readout_ids=["999"], allow_synthetic=True)
    brain = make_brain(synthetic_dataset)
    for duration in [0, -1, float("nan"), 0.00015]:
        with pytest.raises(ValueError):
            brain.step(duration, {})


def test_shuffle_preserves_degrees_and_presynaptic_signed_strength():
    from fly_reembodiment.brain import shuffle_connectivity

    pre = np.array([0, 0, 1, 1, 2, 2, 3, 3])
    post = np.array([1, 2, 2, 3, 3, 0, 0, 1])
    weight = np.array([2.0, 7.0, -3.0, -4.0, 5.0, 6.0, 1.0, 8.0])
    shuffled = shuffle_connectivity(pre, post, weight, seed=14)
    assert np.array_equal(shuffled[0], pre)
    assert np.array_equal(shuffled[2], weight)
    assert Counter(shuffled[1]) == Counter(post)
    assert not np.array_equal(shuffled[1], post)
    assert np.array_equal(shuffle_connectivity(pre, post, weight, seed=14)[1], shuffled[1])


def test_neuron_id_order_is_lossless_and_subset_remaps_indices(synthetic_dataset):
    from fly_reembodiment.brain import FlyWireBrain

    brain = FlyWireBrain(
        synthetic_dataset, readout_ids=["103"], neuron_ids=["103", "101"], allow_synthetic=True
    )
    assert set(brain.neuron_ids) == {"101", "103"}
    assert brain.metadata["neuron_count"] == 2
    assert brain.metadata["edge_count"] == 1
    assert brain.metadata["dataset_kind"] == "synthetic_test_fixture"
    with pytest.raises(KeyError):
        brain.silence(["999"])


def test_scaling_connections_changes_drive_until_reset(synthetic_dataset):
    brain = make_brain(synthetic_dataset, seed=3)
    assert brain.scale_connections([("101", "102")], 0.0, label="cut") == 1
    assert brain.metadata["scaled_connections"][0]["rows"] == 1
    assert brain.step(0.1, {"101": 1000.0})["102"] == 0
    brain.reset(seed=3)
    assert brain.metadata["scaled_connections"] == []
    assert brain.step(0.1, {"101": 1000.0})["102"] > 0
    with pytest.raises(KeyError):
        brain.scale_connections([("101", "999")], 2.0, label="bad")
    with pytest.raises(ValueError):
        brain.scale_connections([("101", "102")], float("nan"), label="bad")


def test_scale_all_weights_needs_one_factor_per_row_and_resets(synthetic_dataset):
    brain = make_brain(synthetic_dataset, seed=5)
    with pytest.raises(ValueError):
        brain.scale_all_weights(np.ones(3), label="wrong length")
    brain.scale_all_weights(np.array([0.0, 1.0, 1.0, 1.0, 1.0]), label="cut 101->102")
    assert brain.step(0.1, {"101": 1000.0})["102"] == 0
    brain.reset(seed=5)
    assert brain.step(0.1, {"101": 1000.0})["102"] > 0


def test_background_drive_is_weaker_than_a_forced_spike_and_resets(synthetic_dataset):
    forced = make_brain(synthetic_dataset, seed=3)
    forced.step(0.1, {"104": 300.0})
    forced_spikes = forced.last_spike_counts["104"]
    weak = make_brain(synthetic_dataset, seed=3)
    assert weak.set_drive_weight(["104"], 2.0, label="test background") == 1
    weak.step(0.1, {"104": 300.0})
    assert weak.last_spike_counts["104"] < forced_spikes  # 2 mV events rarely cross threshold
    assert weak.metadata["drive_weights"][0]["weight_mV"] == 2.0
    weak.reset(seed=3)
    weak.step(0.1, {"104": 300.0})
    assert weak.last_spike_counts["104"] == forced_spikes  # reset restores forced spikes
    with pytest.raises(ValueError, match="weight_mV"):
        weak.set_drive_weight(["104"], 80.0, label="too strong")


def test_clamped_neurons_ignore_brain_input_and_reset_restores(synthetic_dataset):
    brain = make_brain(synthetic_dataset, seed=5)
    brain.step(0.1, {"101": 400.0})
    assert brain.last_spike_counts["102"] > 0  # driven through the 101 -> 102 synapse
    brain.reset(seed=5)
    assert brain.clamp_inputs(["102"], label="receptor") == 2  # rows from 101 and 104
    brain.step(0.1, {"101": 400.0})
    assert brain.last_spike_counts["102"] == 0
    assert brain.metadata["clamped_inputs"] == [{"label": "receptor", "neurons": 1, "rows": 2}]
    brain.reset(seed=5)
    assert brain.metadata["clamped_inputs"] == []
    brain.step(0.1, {"101": 400.0})
    assert brain.last_spike_counts["102"] > 0


def test_type_pairs_finds_the_same_side_relay_to_junction_connections():
    from pathlib import Path

    from fly_reembodiment.brain.symmetry import ANNOTATIONS, type_pairs

    dataset = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
    if not ANNOTATIONS.exists() or not (dataset / "2025_Connectivity_783.parquet").exists():
        pytest.skip("FlyWire data not downloaded")
    pairs = type_pairs(dataset, "M_l2PNl20", "SIP022")
    assert len(pairs) == 2 and len({pre for pre, _ in pairs}) == 2  # one per side
    with pytest.raises(ValueError):
        type_pairs(dataset, "M_l2PNl20", "no such type")


def test_one_sided_rows_cover_exactly_the_unmatched_synapses():
    from pathlib import Path

    from fly_reembodiment.brain.symmetry import ANNOTATIONS, _balance

    dataset = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
    if not ANNOTATIONS.exists() or not (dataset / "2025_Connectivity_783.parquet").exists():
        pytest.skip("FlyWire data not downloaded")
    factors, report, one_sided = _balance(dataset, ANNOTATIONS)
    synapses = pd.read_parquet(
        dataset / "2025_Connectivity_783.parquet", columns=["Connectivity"]
    ).Connectivity.to_numpy()
    assert synapses[one_sided].sum() == report["unmatched_one_sided_synapse_count"]
    assert np.all(factors[one_sided] == 1.0)  # the balance leaves them untouched
