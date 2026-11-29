"""Measured receptor input (orn.py), gap-junction pairs, and electrical coupling in the fast
brain. Synthetic fixtures only inside tests."""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fly_reembodiment import orn
from fly_reembodiment.brain import antennal_lobe as al

TABLE_PATH = Path("configs/circuits/orn_responses_acv_v783.json")


def test_type_responses_add_components_and_cap_at_the_receptor_maximum():
    table = {
        "glomeruli": {
            "A": [
                {
                    "rmax_hz": 100.0,
                    "components": {
                        "x": {"response_hz": 70.0},
                        "y": {"response_hz": 60.0},
                        "z": {"response_hz": None},
                    },
                }
            ],
            "B": [
                {
                    "rmax_hz": float("nan"),
                    "components": {"x": {"response_hz": 30.0}, "y": {"response_hz": -5.0}},
                }
            ],
            "C": [{"rmax_hz": 50.0, "components": {"x": {"response_hz": None}}}],
        }
    }
    assert orn.type_responses(table) == {"A": 100.0, "B": 30.0, "C": 0.0}


def test_shipped_table_has_the_known_vinegar_channels():
    table = json.loads(TABLE_PATH.read_text(encoding="utf-8"))
    r = orn.type_responses(table)
    assert len(r) >= 45
    for glom in ("DM1", "DM4", "VA2", "DP1m"):  # Semmelhack & Wang 2009, Faucher et al. 2013
        assert r[glom] > 50, glom
    assert r["DM1"] > r["DM5"]  # DM5 is not a vinegar channel at the low dose


def _steps(dyn, intensity, seconds, dt=0.02):
    return [dyn.step(intensity, dt) for _ in range(round(seconds / dt))]


def test_dynamics_graded_transient_adapting_and_silent_after_offset():
    dyn = orn.OrnDynamics(np.array([100.0, 0.0]))
    low = _steps(dyn, 0.03, 2.0)
    dyn = orn.OrnDynamics(np.array([100.0, 0.0]))
    mid = _steps(dyn, 0.3, 2.0)
    peak = max(r[0] for r in mid)
    assert peak > max(r[0] for r in low)  # graded with intensity
    assert all(r[1] == 0.0 for r in mid)  # a type with no response stays at rest
    assert mid[-1][0] < 0.7 * peak  # adapts
    off = _steps(dyn, 0.0, 3.0)
    assert min(r[0] for r in off) < -3.0  # undershoot below rest after the odor stops
    assert abs(off[-1][0]) < abs(min(r[0] for r in off))  # and recovers
    assert off[0][0] < mid[-1][0]  # response falls at offset


def test_dynamics_peak_to_500ms_adaptation_near_measured_half():
    dyn = orn.OrnDynamics(np.array([100.0]))
    r = [x[0] for x in _steps(dyn, 0.3, 1.0)]
    peak, at_500 = max(r), r[round(0.5 / 0.02) - 1]
    assert 0.35 < (peak - at_500) / peak < 0.65  # Martelli et al. 2013 about 0.5 (fast odors)


def test_dynamics_reject_bad_input():
    with pytest.raises(ValueError):
        orn.OrnDynamics(np.array([1.0]), k=0.0)
    with pytest.raises(ValueError):
        orn.OrnDynamics(np.array([1.0]), sub_gain=1.0)
    with pytest.raises(ValueError):
        orn.OrnDynamics(np.array([1.0])).step(float("nan"), 0.02)
    with pytest.raises(ValueError):
        orn.OrnDynamics(np.array([1.0])).step(-1.0, 0.02)


def test_gap_junction_pairs_are_the_eln_to_relay_contacts():
    from test_antennal_lobe import ROWS, TABLE  # synthetic rows

    pairs, synapses = al.gap_junction_pairs(ROWS, TABLE)
    assert pairs == [("eln", "pn_dm1")]
    assert synapses.tolist() == [10.0]


# --- electrical coupling in the numba engine, on a tiny synthetic network -------------------

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"


@pytest.fixture(scope="module")
def tiny():
    if not (DATASET / "2025_Connectivity_783.parquet").exists():
        pytest.skip("connectome not cached")
    from fly_reembodiment.brain.fast import FastBrain

    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    members = ids[:6]
    brain = FastBrain(DATASET, members[:2], neuron_ids=members, seed=1)
    return brain, members


def test_gap_junction_passes_depolarisation_to_a_silent_partner(tiny):
    brain, m = tiny
    brain.reset(seed=1)
    brain.set_drive_weight([m[0]], 3.0, label="test")  # 3 mV per input event, not a spike
    brain.add_gap_junctions([(m[0], m[1])], [5.0], label="test")
    brain.step(0.05, {m[0]: 3000.0})
    v = brain.state_snapshot()["voltage_mV"]
    assert v[1] > -52.0 + 0.2  # partner depolarised through the junction
    assert v[3] == -52.0  # unconnected neurons untouched
    # without junctions the partner does not move at all
    brain.reset(seed=1)
    brain.set_drive_weight([m[0]], 3.0, label="test")
    brain.step(0.05, {m[0]: 3000.0})
    assert brain.state_snapshot()["voltage_mV"][1] == -52.0


def test_gap_junction_is_symmetric_and_validated(tiny):
    brain, m = tiny
    brain.reset(seed=1)
    brain.set_drive_weight([m[1]], 3.0, label="test")
    brain.add_gap_junctions([(m[0], m[1])], [5.0], label="test")
    brain.step(0.05, {m[1]: 3000.0})
    v = brain.state_snapshot()["voltage_mV"]
    assert v[0] > -52.0 + 0.2  # coupling works in both directions
    with pytest.raises(ValueError):
        brain.add_gap_junctions([(m[0], m[0])], [1.0], label="self")
    with pytest.raises(ValueError):
        brain.add_gap_junctions([(m[0], m[1])], [-1.0], label="negative")
    brain.reset(seed=1)
    brain.add_gap_junctions([(m[0], m[1]), (m[0], m[2])], [1e6, 1e6], label="too strong")
    info = brain.metadata["gap_junctions"][-1]
    assert info["max_row_sum"] <= 0.9 + 1e-9 and info["pairs_scaled_down"] == 2
    brain.reset(seed=1)
    assert brain.metadata["gap_junctions"] == []
    assert math.isfinite(brain.time_s)


class _FakeBrain:
    def __init__(self, ids):
        self.neuron_ids = tuple(ids)
        self.last_all_counts = np.zeros(len(ids))


def _ctx(odor, dt=0.02):
    from fly_reembodiment.pipeline import StepContext

    return StepContext(0.0, dt, None, None, None, odor=odor)


def test_orn_sense_drives_every_type_per_antenna_with_rest_and_transients():
    if not (DATASET / "2025_Completeness_783.csv").exists():
        pytest.skip("connectome not cached")
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    sense = orn.OrnSense(TABLE_PATH, 8.0, DATASET)
    sense.attach(_FakeBrain(ids), None)
    assert len(sense.types) == 53
    rest = sense.stimulus(_ctx((0.0, 0.0)))
    assert set(rest.values()) == {8.0}
    assert set(rest) == sense.ids and len(sense.ids) > 2000  # every ORN, both antennae
    for _ in range(20):
        on = sense.stimulus(_ctx((0.3, 0.0)))  # odor on the left antenna only
    left = sense.groups["left"][sense.types.index("DM1")]
    right = sense.groups["right"][sense.types.index("DM1")]
    assert all(on[i] > 30.0 for i in left)
    assert all(on[i] == 8.0 for i in right)
    for _ in range(25):
        off = sense.stimulus(_ctx((0.0, 0.0)))
    assert all(off.get(i, 0.0) < 8.0 for i in left)  # silent period after the odor stops
    assert sense.row()["stimulus_rate_hz"][1] == 8.0


def test_activity_monitor_reports_group_rates_and_survives_pickling():
    import pickle

    if not (DATASET / "2025_Completeness_783.csv").exists():
        pytest.skip("connectome not cached")
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    brain = _FakeBrain(ids)
    brain.last_all_counts[:] = 1.0
    monitor = orn.BrainActivityMonitor(DATASET)
    monitor.attach(brain, None)
    assert monitor.stimulus(_ctx((0.0, 0.0))) == {}
    row = monitor.row()
    assert row["brain_mean_hz"] == pytest.approx(50.0)
    assert row["pn_vinegar_hz"] == pytest.approx(50.0)
    assert pickle.loads(pickle.dumps(monitor)).brain is None


def test_gap_junction_strengths_cap_each_neurons_total_coupling():
    rows = pd.DataFrame(
        {
            "pre": ["e1", "e1", "e2"],
            "post": ["p1", "p2", "p1"],
            "excitatory": [True, True, True],
            "synapses": [30, 10, 10],
        }
    )
    table = pd.DataFrame(
        {
            "cell_class": ["ALLN", "ALLN", "ALPN", "ALPN"],
            "cell_type": ["lLN1", "lLN2", "DM1_lPN", "DM1_lPN"],
        },
        index=["e1", "e2", "p1", "p2"],
    )
    pairs, strengths = al.gap_junction_strengths(rows, table, 2.0)
    assert pairs == [("e1", "p1"), ("e1", "p2"), ("e2", "p1")]
    total = {}
    for (a, b), s in zip(pairs, strengths, strict=True):
        total[a] = total.get(a, 0.0) + s
        total[b] = total.get(b, 0.0) + s
    assert max(total.values()) <= 2.0 + 1e-9
    assert strengths[0] > strengths[1]  # relative contact size is kept
