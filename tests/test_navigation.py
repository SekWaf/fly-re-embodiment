import math
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from fly_reembodiment.brain import compass
from fly_reembodiment.navigation import (
    CxSteeringReadout,
    GoalSense,
    HeadingSense,
    UpwindGoalSense,
)
from fly_reembodiment.pipeline import StepContext


def _ctx(yaw=0.0, dt=0.02):
    return StepContext(t=0.0, dt=dt, obs=SimpleNamespace(yaw_rad=yaw), body=None, food=None)


def _synthetic_ring(n=16, per=3):
    """EPG groups on a ring: group k reads PEN k, PEN k writes group k+1. Synthetic, not fly data."""
    epg = [f"e{k}_{j}" for k in range(n) for j in range(per)]
    pen = [f"p{k}_{j}" for k in range(n) for j in range(2)]
    pfl = [f"f{k}" for k in range(n)]
    types = {i: "EPG" for i in epg} | {i: "PEN_a(PEN1)" for i in pen} | {i: "PFL3" for i in pfl}
    table = pd.DataFrame({"cell_type": pd.Series(types), "cell_class": "CX", "side": "left"})
    rows = []
    for k in range(n):
        for j in range(per):
            for q in range(2):
                rows.append((f"e{k}_{j}", f"p{k}_{q}", 5))
                rows.append((f"p{k}_{q}", f"e{(k + 1) % n}_{j}", 5))
            rows.append((f"e{k}_{j}", f"f{k}", 5))
            rows.append((f"e{k}_{j}", f"f{(k - 1) % n}", 5))
    rows = pd.DataFrame(rows, columns=["pre", "post", "synapses"])
    return table, rows


def test_compass_map_recovers_a_ring_up_to_rotation_and_direction():
    table, rows = _synthetic_ring()
    cmap = compass.build_compass_map(table, rows)
    assert cmap.group_sizes == [3] * 16
    position = {k: {cmap.group[i] for i in ids} for k, ids in enumerate(cmap.members)}
    assert all(len(v) == 1 for v in position.values())
    true = [int(cmap.members[k][0].split("_")[0][1:]) for k in range(16)]
    steps = {(b - a) % 16 for a, b in zip(true, true[1:] + true[:1], strict=True)}
    assert steps in ({1}, {15})  # neighbours stay neighbours


def test_ring_check_beats_random_orders_on_the_synthetic_ring():
    table, rows = _synthetic_ring()
    cmap = compass.build_compass_map(table, rows)
    checks = compass.ring_checks(cmap, table, rows, n_null=100)
    assert checks["PFL3"]["true"] > 0.97
    assert checks["PFL3"]["p"] < 0.05


def test_bump_peaks_at_the_heading_and_is_zero_outside():
    table, rows = _synthetic_ring()
    cmap = compass.build_compass_map(table, rows)
    k = 5
    rates = cmap.bump(float(cmap.phase_rad[k]), peak_hz=100.0)
    assert max(rates.values()) == pytest.approx(100.0)
    assert set(cmap.members[k]) <= {i for i, r in rates.items() if r == pytest.approx(100.0)}
    assert not any(i in rates for i in cmap.members[(k + 8) % 16])
    assert len(rates) < len(cmap.epg_ids)


def test_heading_sense_follows_yaw_with_sign_and_offset():
    table, rows = _synthetic_ring()
    cmap = compass.build_compass_map(table, rows)
    sense = HeadingSense(cmap, sign=1)
    a = sense.stimulus(_ctx(0.0))
    b = sense.stimulus(_ctx(math.pi / 2))
    assert a != b and sense.row()["compass_phase_deg"] == pytest.approx(90.0)
    flipped = HeadingSense(cmap)  # default sign -1
    flipped.stimulus(_ctx(math.pi / 2))
    assert flipped.row()["compass_phase_deg"] == pytest.approx(-90.0)
    assert sense.provenance.kind == "stand-in"
    with pytest.raises(ValueError):
        HeadingSense(cmap, sign=0)


def test_goal_sense_is_gated_by_the_callers_signal():
    ctx = _ctx()
    ctx.extra["odor_hz"] = 0.0
    goal = GoalSense(["a", "b"], 80.0, gate=lambda c: c.extra["odor_hz"] > 5)
    assert goal.stimulus(ctx) == {}
    ctx.extra["odor_hz"] = 20.0
    assert goal.stimulus(ctx) == {"a": 80.0, "b": 80.0}
    assert GoalSense(["a"]).stimulus(ctx) == {"a": 100.0}
    with pytest.raises(ValueError):
        GoalSense([])


def test_cx_readout_turns_toward_the_stronger_left_and_ignores_equal_input():
    readout = CxSteeringReadout({"left": ["l1", "l2"], "right": ["r1"]}, scale_hz=50.0, tau_s=0.0)
    assert readout.readout_ids == ["l1", "l2", "r1"]
    out = readout.read({"l1": 40.0, "l2": 40.0, "r1": 0.0}, _ctx())
    assert out["turn"] > 0.9
    out = readout.read({"l1": 0.0, "l2": 0.0, "r1": 60.0}, _ctx())
    assert out["turn"] < -0.5
    out = readout.read({"l1": 10.0, "l2": 10.0, "r1": 20.0}, _ctx())
    assert out["turn"] == pytest.approx(0.0)
    leaning = CxSteeringReadout({"left": ["l"], "right": ["r"]}, lean=0.1, tau_s=0.0)
    assert abs(leaning.read({"l": 11.0, "r": 9.0}, _ctx())["turn"]) < abs(
        np.tanh(2.0 / 50.0) + 1e-9
    )
    readout.reset()
    assert readout.filtered == 0.0


def test_cx_readout_low_pass_needs_several_steps():
    readout = CxSteeringReadout({"left": ["l"], "right": ["r"]}, tau_s=0.1)
    first = readout.read({"l": 50.0, "r": 0.0}, _ctx(dt=0.02))["turn"]
    for _ in range(40):
        last = readout.read({"l": 50.0, "r": 0.0}, _ctx(dt=0.02))["turn"]
    assert 0 < first < last
    with pytest.raises(ValueError):
        CxSteeringReadout({"left": [], "right": ["r"]})


def _pfl3_world(n=16, per=3, shift=6):
    """Synthetic: left PFL3 k reads EPG group k, right PFL3 k reads group k+shift, same goal input."""
    table, rows = _synthetic_ring(n, per)
    table = table[table.cell_type != "PFL3"]
    rows = rows[~rows.post.str.startswith("f")]
    ids, types, sides, extra = [], [], [], []
    for k in range(n):
        ids += [f"fl{k}", f"fr{k}", f"g{k}"]
        types += ["PFL3", "PFL3", "FC2B"]
        sides += ["left", "right", "left"]
        for j in range(per):
            extra.append((f"e{k}_{j}", f"fl{k}", 5))
            extra.append((f"e{(k + shift) % n}_{j}", f"fr{k}", 5))
        extra += [(f"g{k}", f"fl{k}", 9), (f"g{k}", f"fr{k}", 9)]
    add = pd.DataFrame({"cell_type": types, "cell_class": "CX", "side": sides}, index=ids)
    table = pd.concat([table[["cell_type", "cell_class", "side"]], add])
    rows = pd.concat(
        [rows, pd.DataFrame(extra, columns=["pre", "post", "synapses"])], ignore_index=True
    )
    return table, rows


def test_pfl3_pairs_recover_the_right_left_shift_and_goal_phases():
    table, rows = _pfl3_world()
    cmap = compass.build_compass_map(table, rows)
    column, gaps, cos = compass.pfl3_columns(cmap, table, rows)
    assert len(column) == 32 and cos > 0.9
    shifted = [min(g, 360 - g) for g in gaps]
    assert all(s == pytest.approx(135.0, abs=1.0) for s in shifted)
    phases = compass.goal_phases(rows, [f"g{k}" for k in range(16)], column)
    assert len(phases) == 16
    for k in range(16):  # each goal neuron sits at its pair's column phase
        assert phases[f"g{k}"] == pytest.approx(column[f"fl{k}"])


def test_phase_bump_selects_neurons_near_the_centre():
    phases = {"a": 0.0, "b": math.pi / 4, "c": math.pi, "d": -math.pi / 2}
    rates = compass.phase_bump(phases, 0.0, 100.0)
    assert rates["a"] == pytest.approx(100.0)
    assert 0 < rates["b"] < 100 and "c" not in rates and "d" not in rates
    assert compass.phase_bump(phases, math.pi, 50.0) == {"c": pytest.approx(50.0)}


def test_upwind_goal_sits_at_the_upwind_phase_and_needs_wind_and_gate():
    table, rows = _synthetic_ring()
    cmap = compass.build_compass_map(table, rows)
    heading = HeadingSense(cmap, sign=1)
    phases = {f"g{k}": float(cmap.phase_rad[k]) for k in range(16)}
    ctx = _ctx(0.3)
    ctx.extra["smell"] = 0.0
    sense = UpwindGoalSense(phases, heading, 80.0, gate=lambda c: c.extra["smell"] > 0)
    assert sense.stimulus(ctx) == {}  # no wind known
    ctx.wind_from_rad = math.pi
    assert sense.stimulus(ctx) == {}  # gate closed
    ctx.extra["smell"] = 1.0
    rates = sense.stimulus(ctx)
    assert max(rates, key=rates.get) == "g8" and rates["g8"] == pytest.approx(80.0)
    assert sense.provenance.kind == "stand-in" and sense.row() == {"upwind_goal_on": True}
    with pytest.raises(ValueError):
        UpwindGoalSense({}, heading)


def test_rate_gate_opens_on_the_brains_smell_rate_and_resets():
    from fly_reembodiment.navigation import GateOpen, RateGate

    gate = RateGate(["a", "b"], threshold_hz=5.0, tau_s=0.0)
    open_when = GateOpen(gate)
    assert gate.read({"a": 2.0, "b": 2.0}, _ctx()) == {} and not open_when(_ctx())
    gate.read({"a": 20.0, "b": 0.0}, _ctx())
    assert open_when(_ctx()) and gate.row()["smell_gate_open"] is True
    gate.reset()
    assert not open_when(_ctx()) and not GateOpen(None)(_ctx())
    with pytest.raises(ValueError):
        RateGate([])
    import pickle

    pickle.dumps(open_when)  # checkpoints pickle the parts


def test_silence_neurons_silences_at_attach():
    from fly_reembodiment.navigation import SilenceNeurons

    class Brain:
        silenced = None

        def silence(self, ids):
            self.silenced = list(ids)

    brain = Brain()
    SilenceNeurons(["x", "y"]).attach(brain, None)
    assert brain.silenced == ["x", "y"]


def test_cx_steering_replaces_the_old_steering_readout(monkeypatch):
    import fly_reembodiment.navigation as nav
    from fly_reembodiment.foraging import Parts

    old = CxSteeringReadout({"left": ["l"], "right": ["r"]})
    new = CxSteeringReadout({"left": ["L"], "right": ["R"]}, name="cx_steering_new")
    other = object()
    parts = Parts(readouts=[old, other], steering=old)
    gate = nav.RateGate(["g"])
    monkeypatch.setattr(
        nav,
        "build_cx_parts",
        lambda spec, dataset: {"senses": ["s"], "readout": new, "readouts": [gate]},
    )
    nav.add_cx_parts(parts, {"navigation_cx": {}}, "unused")
    assert parts.readouts == [other, new, gate] and parts.steering is new
    assert parts.senses == ["s"]
    monkeypatch.undo()
    with pytest.raises(ValueError, match="unknown keys"):
        nav.build_cx_parts({"bogus": 1}, "unused")
