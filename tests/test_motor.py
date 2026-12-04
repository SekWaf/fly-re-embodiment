"""Measured motor mappings (src/fly_reembodiment/motor.py): steering from DNa02/DNa01/DNg13 and
forward drive from walking-command neurons. No brain: rates are given by hand."""

import math

import numpy as np
import pandas as pd
import pytest

from fly_reembodiment import motor
from fly_reembodiment.foraging import BehaviourChooser, ReachEating
from fly_reembodiment.pipeline import ReadoutContext, StepContext

DT = 0.02
GROUP_NAMES = ("DNa01", "DNa02", "DNg13", "P9", "oDN1", "RRN")
IDS = {g: {"left": [f"{g}L"], "right": [f"{g}R"]} for g in GROUP_NAMES}
STEER = {"left": ["DNa01L", "DNa02L"], "right": ["DNa01R", "DNa02R"]}


def ctx(t=0.0):
    return ReadoutContext(t, DT, False, {})


def rates(**kw):
    out = {i: 0.0 for g in IDS.values() for s in g.values() for i in s}
    out.update(kw)
    return out


def steer(**kw):
    return motor.MeasuredSteeringReadout(STEER, IDS, 0.4, **kw)


def run(readout, r, seconds):
    out = None
    for k in range(round(seconds / DT)):
        out = readout.read(r, ctx(k * DT))
    return out


def test_kernels_have_unit_area_and_peak_near_130_ms():
    for shape, scale in (motor.DNA02_KERNEL, motor.DNA01_KERNEL):
        k = motor.gamma_kernel(shape, scale, DT)
        assert k.sum() == pytest.approx(1.0)
        assert 0.10 <= (np.argmax(k) + 0.5) * DT <= 0.16


def test_body_calibration_fit_is_close_to_the_table():
    slope, worst = motor.fit_yaw_per_drive()
    assert slope == pytest.approx(motor.YAW_DEG_S_PER_DRIVE, abs=1.0)
    assert worst < 20.0


def test_steady_gain_is_the_measured_slope_and_left_dna_turns_left():
    r = steer()
    run(r, rates(DNa02L=50.0), 1.5)
    assert r.filtered == pytest.approx(motor.DNA02_GAIN * 50.0, rel=0.02)
    r = steer()
    run(r, rates(DNa01L=50.0), 1.5)
    assert r.filtered == pytest.approx(motor.DNA01_GAIN * 50.0, rel=0.02)
    assert motor.DNA02_GAIN > 3 * motor.DNA01_GAIN


def test_difference_not_sum_and_right_turns_right():
    r = steer()
    run(r, rates(DNa02L=60.0, DNa02R=60.0), 1.5)
    assert abs(r.filtered) < 1e-6
    r = steer()
    signals = run(r, rates(DNa02R=40.0), 1.5)
    assert r.filtered < 0 and signals["turn"] < 0
    dl, dr = signals["turn_delta"]
    assert dr < 0 and dl == 0  # a right turn slows the right (ipsilateral) side


def test_response_lags_the_neurons_by_about_150_ms():
    r = steer()
    trace = []
    for k in range(40):
        r.read(rates(DNa02L=80.0), ctx(k * DT))
        trace.append(r.filtered)
    assert trace[1] < 0.05 * trace[-1]
    half = next(k for k, v in enumerate(trace) if v > 0.5 * trace[-1])
    assert 0.10 <= half * DT <= 0.22


def test_reflected_strides_use_only_the_measured_neural_turn():
    chooser = BehaviourChooser(ReachEating(1.3, 0.4), 0.43, 0.4, reflected_stride_turns=True)
    assert chooser.walk({"turn_delta": (-1.2, 0.0)}) == pytest.approx((-0.6, 0.6))
    assert chooser.walk({"turn_delta": (0.0, -1.2)}) == pytest.approx((0.6, -0.6))
    assert chooser.walk({"turn_delta": (0.0, 0.0)}) == (0.43, 0.43)
    with pytest.raises(RuntimeError, match="exclusive neural steering"):
        chooser.walk({"turn_delta": (0.0, 0.0), "search_turn": (30, 30, 0.5, 0.0)})


def test_stationary_yaw_curve_uses_only_the_requested_yaw_and_zero_forward_drive():
    curve = {"yaw_deg_s": [0, 10, 30], "drive_difference": [0, 0.3, 0.9]}
    motor.validate_stationary_yaw_curve(curve)
    chooser = BehaviourChooser(
        ReachEating(1.3, 0.4), 0.43, 0.4, reflected_stride_turns=True,
        preserve_forward=True, stationary_yaw_curve=curve,
    )
    delta = motor.drive_difference(20)
    stationary = {"forward": 0.0, "turn_delta": (-delta, 0)}
    assert chooser.walk(stationary) == pytest.approx((-0.3, 0.3))
    assert chooser.walk(stationary | {"turn_delta": (0, -delta)}) == pytest.approx((0.3, -0.3))
    assert chooser.walk(stationary | {"turn_delta": (0, 0)}) == (0, 0)
    assert chooser.walk(stationary | {"turn_delta": (-2, 0)}) == (-0.45, 0.45)
    assert chooser.walk(stationary | {"forward": 0.1}) == motor.reflected_turn_drive(
        0.1, (-delta, 0), preserve_forward=True,
    )


@pytest.mark.parametrize("yaw, difference", [([0, 4, 4], [0, 1, 2]), ([0, 4], [0, 4]), ([2, 4], [0, 1]),
                                              ([0, math.nan], [0, 1])])
def test_stationary_yaw_validates_an_increasing_physical_curve(yaw, difference):
    with pytest.raises(ValueError, match="opposed-drive limits"):
        motor.validate_stationary_yaw_curve({"yaw_deg_s": yaw, "drive_difference": difference})


@pytest.mark.parametrize("delta", [(-1.2, 0), (0, -1.2), (-2.8, 0), (-8, 0), (0, 0)])
def test_contact_approach_preserves_forward_without_changing_neural_yaw(delta):
    chooser = BehaviourChooser(ReachEating(1.3, 0.4), 0.43, 0.4, reflected_stride_turns=True)
    signals = {"turn_delta": delta, "forward": 0.25}
    baseline = chooser.walk(signals)
    left, right = chooser.walk(signals | {"feeding_approach": True})
    difference = baseline[1] - baseline[0]
    assert right - left == pytest.approx(difference)
    assert (left + right) / 2 == pytest.approx(min(0.25, 1.5 - abs(difference) / 2))
    assert max(abs(left), abs(right)) <= 1.5


def test_big_asymmetry_reaches_saccade_speeds_through_the_body_range():
    r = steer()
    signals = run(r, rates(DNa02L=90.0, DNa02R=0.0), 1.5)
    assert r.filtered > 300.0  # requested, from the measured gain
    left, right = motor.apply_turn_delta(1.0, signals["turn_delta"], 0.4)
    yaw = motor.YAW_DEG_S_PER_DRIVE * (right - left)
    assert yaw > 200.0  # real saccades exceed 200 deg/s
    assert left >= -0.4 - 1e-9  # not past the body's reverse limit


def test_dng13_speeds_the_opposite_side():
    r = steer(dng13_gain=2.0)
    signals = run(r, rates(DNg13L=50.0), 1.5)
    dl, dr = signals["turn_delta"]
    assert dr > 0 and dl == 0  # left DNg13: longer steps on the right
    assert r.filtered > 0  # and the body turns left (ipsiversive)
    assert "DNg13L" in r.readout_ids
    assert "DNg13L" not in steer().readout_ids


def test_lean_removes_a_constant_left_bias():
    r = steer(lean=0.1)
    run(r, rates(DNa02L=55.0, DNa02R=45.0), 1.5)
    assert abs(r.filtered) < 1e-6


def test_gain_validation():
    with pytest.raises(ValueError):
        steer(dna02_gain=-1.0)
    with pytest.raises(ValueError):
        motor.MeasuredSteeringReadout(STEER, IDS, 3.0)


def test_apply_turn_delta_limits():
    assert motor.apply_turn_delta(1.0, (-0.5, 0.0), 0.4) == (0.5, 1.0)
    assert motor.apply_turn_delta(1.0, (-3.0, 0.0), 0.4)[0] == pytest.approx(-0.4)
    assert motor.apply_turn_delta(1.0, (0.0, 3.0), 0.4)[1] == 1.5
    assert motor.apply_turn_delta(0.5, (-3.0, 0.0), 0.4)[0] == pytest.approx(-0.2)


def test_forward_only_turns_preserve_difference_until_saturation():
    c = BehaviourChooser(ReachEating(1.3, 0.4), 0.43, 0.4, forward_only_turns=True)
    assert c.walk({"turn_delta": (0.0, 0.0)}) == (0.43, 0.43)
    assert c.walk({"turn_delta": (-0.2, 0.0)}) == pytest.approx((0.23, 0.43))
    assert c.walk({"turn_delta": (-0.7, 0.0)}) == pytest.approx((0.0, 0.7))
    assert c.walk({"turn_delta": (0.0, -0.7)}) == pytest.approx((0.7, 0.0))
    assert c.walk({"turn_delta": (-3.0, 0.0)}) == (0.0, 1.5)


def test_chooser_uses_turn_delta_and_stop():
    c = BehaviourChooser(ReachEating(1.3, 0.4, False), 1.0, 0.4)
    assert c.walk({"turn": 1.0, "turn_delta": (-0.5, 0.0)}) == (0.5, 1.0)
    assert c.walk({"turn": 0.0, "stop": True}) == (0.0, 0.0)
    assert c.walk({"turn": 0.0}) == (1.0, 1.0)  # no turn_delta: the old hand-made rule


def test_speed_readout_follows_command_neuron_rate():
    ids = ["RRNL", "RRNR"]
    s = motor.WalkingCommandReadout(ids, 10.0, 20.0, 1.0, 0.3, 1.5, 0.1)
    assert run(s, {"RRNL": 10.0, "RRNR": 10.0}, 1.0)["forward"] == pytest.approx(1.0, abs=0.01)
    assert run(s, {"RRNL": 20.0, "RRNR": 20.0}, 2.0)["forward"] == pytest.approx(
        1.5
    )  # +10 Hz: half
    assert run(s, {"RRNL": 100.0, "RRNR": 100.0}, 2.0)["forward"] == pytest.approx(1.5)  # ceiling
    assert run(s, {"RRNL": 0.0, "RRNR": 0.0}, 3.0)["forward"] == pytest.approx(0.5, abs=0.01)
    assert run(s, {"RRNL": 0.0, "RRNR": 0.0}, 3.0)["forward"] >= 0.3  # floor
    s.reset()
    assert s.forward == 1.0
    with pytest.raises(ValueError):
        motor.WalkingCommandReadout([], 1.0)
    with pytest.raises(ValueError):
        motor.WalkingCommandReadout(ids, 1.0, 0.0)
    assert s.provenance.kind == "brain"


def test_type_ids_both_sides_and_missing_type():
    table = pd.DataFrame(
        {"cell_type": ["DNg100", "DNg100", "DNa02"], "side": ["left", "right", "left"]},
        index=["a", "b", "c"],
    )
    assert motor.type_ids(table, ["DNg100"]) == ["a", "b"]
    with pytest.raises(ValueError):
        motor.type_ids(table, ["nothing"])


def test_direct_stimulus_window_and_baseline():
    d = motor.DirectStimulus(
        [{"ids": ["a"], "rate_hz": 90.0, "start_s": 1.0, "stop_s": 2.0}],
        {"ids": ["a", "b"], "rate_hz": 40.0},
    )

    def at(t):
        return d.stimulus(StepContext(t, DT, None, None, None))

    assert at(0.5) == {"a": 40.0, "b": 40.0}
    assert at(1.5) == {"a": 90.0, "b": 40.0}
    assert at(2.0) == {"a": 40.0, "b": 40.0}
    assert d.provenance.kind == "stand-in"


def test_motor_ids_from_annotation_table():
    kinds = [
        ("DNa01", ""),
        ("DNa02", ""),
        ("DNg13", ""),
        ("DNp09", "DNp09"),
        ("DNp71", "DNp09"),
        ("DNg97", ""),
        ("CB0257", "CL249"),
        ("DNp71", "other"),
    ]
    rows = [
        {"root_id": f"{k}{side}", "cell_type": ct, "hemibrain_type": hb, "side": side}
        for k, (ct, hb) in enumerate(kinds)
        for side in ("left", "right")
    ]
    table = pd.DataFrame(rows).set_index("root_id")
    ids = motor.motor_ids(table)
    assert ids["P9"]["left"] == ["3left", "4left"]  # both DNp09 types, not the unrelated DNp71
    assert ids["RRN"]["right"] == ["6right"]
    with pytest.raises(ValueError):
        motor.motor_ids(table[table.cell_type != "CB0257"])


def test_drive_difference_inverse_of_calibration():
    assert math.isclose(motor.drive_difference(199.0), 1.0, rel_tol=0.01)


def test_make_parts_rejects_unknown_mappings_and_keeps_defaults(tmp_path):
    from fly_reembodiment import foraging

    circuit = {
        "input_ids": {"left": ["a"], "right": ["b"]},
        "steering_ids": {"left": ["c"], "right": ["d"]},
    }
    base = {
        "rate_max_hz": 150.0,
        "steer_scale_hz": 20.0,
        "steer_tau_s": 0.3,
        "base_drive": 1.0,
        "max_reverse": 0.4,
    }
    with pytest.raises(ValueError, match="motor_mapping"):
        foraging.make_parts(base | {"motor_mapping": "other"}, tmp_path, circuit, False)
    with pytest.raises(ValueError, match="speed_mapping"):
        foraging.make_parts(base | {"speed_mapping": "other"}, tmp_path, circuit, False)
    parts = foraging.make_parts(base, tmp_path, circuit, False)
    assert type(parts.steering).__name__ == "SteeringReadout"
    assert parts.speed is None
