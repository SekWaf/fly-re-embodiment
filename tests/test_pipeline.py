"""Closed-loop part contracts (pipeline.py) and parts (parts.py). Synthetic IDs only."""

import pytest

from fly_reembodiment.parts import (
    LegTasteSense,
    MouthTasteSense,
    SmellSense,
    SteeringReadout,
    WalkingStateDrive,
    turn_to_drive,
)
from fly_reembodiment.pipeline import (
    Provenance,
    ReadoutContext,
    StepContext,
    check_readouts,
    collect_signals,
    ledger,
    merge_stimuli,
)


def _ctx(**kw):
    base = {"t": 0.0, "dt": 0.02, "obs": None, "body": None, "food": None}
    return StepContext(**(base | kw))


def test_provenance_needs_a_known_kind_and_words():
    assert Provenance("brain", "aDN1 -> groom").kind == "brain"
    with pytest.raises(ValueError):
        Provenance("magic", "x")
    with pytest.raises(ValueError):
        Provenance("hand-made", " ")


def test_merge_takes_the_highest_rate_but_keeps_smell_exclusive():
    merged = merge_stimuli([("wind", {"j": 10.0}), ("dust", {"j": 200.0, "k": 5.0})])
    assert merged == {"j": 200.0, "k": 5.0}
    with pytest.raises(ValueError, match="overlaps"):
        merge_stimuli([("smell", {"o": 8.0}), ("vision", {"o": 1.0})], exclusive=("smell",))
    with pytest.raises(ValueError, match="overlaps"):
        merge_stimuli([("vision", {"o": 1.0}), ("smell", {"o": 8.0})], exclusive=("smell",))


def test_smell_adds_odor_on_top_of_resting_firing_on_its_own_side():
    smell = SmellSense({"left": ["1"], "right": ["2"]}, spontaneous={"1": 8.0, "2": 8.0, "3": 8.0})
    rates = smell.stimulus(_ctx(odor=(1.0, 0.0)))
    assert rates == {"1": 158.0, "2": 8.0, "3": 8.0}
    assert smell.row() == {"stimulus_rate_hz": [150.0, 0.0]}
    assert smell.provenance.kind == "hand-made" and "8 Hz" in smell.provenance.what


def test_steering_readout_turns_toward_the_busier_side_and_resets():
    readout = SteeringReadout({"left": ["a"], "right": ["b"]}, scale_hz=20.0, tau_s=0.1)
    for _ in range(30):
        turn = readout.read({"a": 40.0, "b": 0.0}, ReadoutContext(0.0, 0.02, False, {}))["turn"]
    assert turn > 0.5 and readout.steer_hz == [40.0, 0.0]
    readout.reset()
    assert readout.filtered == 0.0
    left, right = turn_to_drive(turn, 1.0, 0.4)
    assert left < right == 1.0
    assert turn_to_drive(0.0, 1.0, 0.4) == (1.0, 1.0)


def test_walking_drive_installs_its_weight_once_and_drives_only_its_neurons():
    class Brain:
        def set_drive_weight(self, ids, weight_mV, *, label):
            self.weight = (list(ids), weight_mV, label)

    brain, drive = Brain(), WalkingStateDrive(["a", "b"], 400.0, 2.0)
    drive.attach(brain, None)
    assert brain.weight == (["a", "b"], 2.0, "DN background drive")
    assert drive.stimulus(_ctx()) == {"a": 400.0, "b": 400.0}
    assert drive.provenance.kind == "stand-in"
    with pytest.raises(ValueError):
        WalkingStateDrive(["a"], -1.0)


def test_taste_parts_follow_eating_and_feet():
    mouth = MouthTasteSense(["s", "w"], 100.0)
    assert mouth.stimulus(_ctx(eating=False)) == {"s": 0.0, "w": 0.0}
    assert mouth.stimulus(_ctx(eating=True)) == {"s": 100.0, "w": 100.0}
    legs = LegTasteSense({"left": ["L"], "right": ["R"]}, 50.0)
    assert legs.stimulus(_ctx(extra={"feet_on_food": ["rf", "rm"]})) == {"R": 50.0}
    assert legs.stimulus(_ctx()) == {}
    rows = ledger([mouth, legs])
    assert [r["kind"] for r in rows] == ["hand-made", "stand-in"]


class _Emit:
    def __init__(self, name, signals, ids=()):
        self.name, self.signals, self.readout_ids = name, signals, list(ids)

    def read(self, rates, ctx):
        return dict(self.signals)


def test_signals_must_come_from_one_readout_and_neurons_must_be_recorded():
    ctx = ReadoutContext(0.0, 0.02, False, {})
    assert collect_signals([_Emit("a", {"turn": 0.1}), _Emit("b", {"eat": True})], {}, ctx) == {
        "turn": 0.1,
        "eat": True,
    }
    with pytest.raises(ValueError, match="both emit"):
        collect_signals([_Emit("a", {"turn": 0.1}), _Emit("b", {"turn": 0.2})], {}, ctx)
    check_readouts([_Emit("a", {}, ["1"])], ["1", "2"])
    with pytest.raises(ValueError, match="unrecorded"):
        check_readouts([_Emit("a", {}, ["3"])], ["1", "2"])


def test_chooser_eats_by_its_rule_and_walks_by_signals():
    from fly_reembodiment.foraging import BehaviourChooser, ReachEating

    chooser = BehaviourChooser(ReachEating(1.3, 0.4), base_drive=1.0, max_reverse=0.4)
    assert not chooser.start_eating(0.0, 2.0, [], {})
    assert chooser.start_eating(0.1, 1.0, [], {}) and chooser.eating
    assert not chooser.finish_eating(0.2, 0.02, {})
    assert chooser.finish_eating(0.48, 0.02, {}) and not chooser.eating
    assert chooser.walk({"turn": 0.0}) == (1.0, 1.0)
    assert chooser.walk({"turn": 0.0, "forward": 0.5}) == (0.5, 0.5)
    assert chooser.walk({"turn": 0.0, "stop": True}) == (0.0, 0.0)


def test_extra_parts_must_live_in_the_package():
    from fly_reembodiment.foraging import extra_parts

    assert extra_parts({}, None, {}) == []
    with pytest.raises(ValueError, match="fly_reembodiment"):
        extra_parts({"extra_parts": ["os:system"]}, None, {})


def test_groom_readout_reads_the_decoders_neurons_and_dust_clears_by_strength():
    from fly_reembodiment.control import GroomingDecoder
    from fly_reembodiment.foraging import Dust
    from fly_reembodiment.parts import GroomReadout

    decoder = GroomingDecoder(["22"], 5.0, 20.0, 0.05)
    readout = GroomReadout(decoder)
    assert readout.readout_ids == ["22"]
    dust = Dust(["11"], decoder, [0.0], 200.0, 0.4)
    dust.stimulus(0.0, 0.02)
    strength = 0.0
    for _ in range(10):
        strength = readout.read({"22": 100.0}, ReadoutContext(0.0, 0.02, False, {}))["groom"]
        dust.clear(strength, 0.02)
    assert strength > 0 and dust.level < 1.0


def test_brain_eating_starts_on_the_eat_signal_and_lasts_a_meal():
    from fly_reembodiment.foraging import BehaviourChooser, BrainEating

    chooser = BehaviourChooser(BrainEating(0.4), base_drive=1.0, max_reverse=0.4)
    assert not chooser.start_eating(0.0, 0.1, ["lf"], {})  # contact alone does not start it
    assert chooser.start_eating(0.1, 9.0, [], {"eat": True})
    assert chooser.eat_rule.provenance.kind == "brain"
    assert chooser.finish_eating(0.48, 0.02, {"eat": True})


def test_leg_sugar_brake_slows_walking_on_sugar_and_holds():
    from fly_reembodiment.feeding import LegSugarBrake
    from fly_reembodiment.foraging import BehaviourChooser, BrainEating, make_brake

    brake = LegSugarBrake(0.2, 0.3)
    chooser = BehaviourChooser(BrainEating(0.4), base_drive=1.0, max_reverse=0.4, brake=brake)
    chooser.feel(0.0, [], "sugar")
    assert chooser.walk({"turn": 0.0}) == (1.0, 1.0)
    chooser.feel(0.1, ["lf"], "bitter")  # leg sweet neurons ignore bitter food
    assert not brake.active
    chooser.feel(0.2, ["lf"], "sugar")
    assert brake.active and chooser.walk({"turn": 0.0}) == (0.2, 0.2)
    chooser.feel(0.48, [], "sugar")  # within hold_s of the last contact
    assert brake.active
    chooser.feel(0.52, [], "sugar")
    assert not brake.active and brake.row() == {"leg_brake": False}
    assert brake.provenance.kind == "stand-in"
    control = LegSugarBrake(0.2, 0.0, any_food=True)
    control.feel(0.0, ["rf"], "none")
    assert control.active
    control.feel(0.02, [], "none")
    assert not control.active
    assert make_brake({}) is None
    assert make_brake({"leg_sugar_brake": {"factor": 0.3, "hold_s": 0.5}}).factor == 0.3
    with pytest.raises(ValueError, match="unknown"):
        make_brake({"leg_sugar_brake": {"factor": 0.3, "hold_s": 0.5, "speed": 1}})
    with pytest.raises(ValueError):
        LegSugarBrake(1.5, 0.1)


def test_leg_sugar_brake_also_slows_the_search_turn():
    from fly_reembodiment.feeding import LegSugarBrake
    from fly_reembodiment.foraging import BehaviourChooser, BrainEating

    brake = LegSugarBrake(0.15, 0.5)
    chooser = BehaviourChooser(BrainEating(0.4), base_drive=0.43, max_reverse=0.4, brake=brake)
    pivot = {"turn": 0.0, "search_turn": (90.0, 45.0, 0.43, 0.0)}  # full pivot to the left
    assert chooser.walk(pivot) == pytest.approx((0.0, 0.43))
    chooser.feel(0.0, ["lf"], "sugar")
    assert chooser.walk(pivot) == pytest.approx((0.0, 0.15 * 0.43))


def test_leg_sugar_brake_can_slow_walking_and_turning_separately():
    from fly_reembodiment.feeding import LegSugarBrake
    from fly_reembodiment.foraging import BehaviourChooser, BrainEating, make_brake

    brake = LegSugarBrake(0.4, 0.5, turn_factor=1.5)
    chooser = BehaviourChooser(BrainEating(0.4), base_drive=0.43, max_reverse=0.4, brake=brake)
    turn = {"turn_delta": (0.1, -0.1)}
    assert chooser.walk(turn) == pytest.approx((0.53, 0.33))  # off sugar: unchanged
    chooser.feel(0.0, ["lf"], "sugar")
    # common 0.43 x 0.4, difference 0.1 x 1.5
    assert chooser.walk(turn) == pytest.approx((0.172 + 0.15, 0.172 - 0.15))
    hard = {"turn_delta": (0.3, -0.6)}  # the inner side stops at the walking floor -0.4 x 0.43
    assert chooser.walk(hard)[1] == pytest.approx(-0.172)
    assert "turning x1.5" in brake.provenance.what
    spec = {"leg_sugar_brake": {"factor": 0.4, "hold_s": 0.5, "turn_factor": 1.5}}
    assert make_brake(spec).turn_factor == 1.5
    assert make_brake({"leg_sugar_brake": {"factor": 0.4, "hold_s": 0.5}}).turn_factor is None
    with pytest.raises(ValueError):
        LegSugarBrake(0.4, 0.5, turn_factor=-1.0)


def test_brake_is_refused_where_the_brain_does_not_walk():
    import tomllib
    from pathlib import Path

    from fly_reembodiment.foraging import validate_food_config

    toml = Path(__file__).resolve().parents[1] / "configs" / "food_brain.toml"
    base = tomllib.loads(toml.read_text(encoding="utf-8")) | {
        "steering": "brain",
        "leg_sugar_brake": {"factor": 0.2, "hold_s": 0.5},
    }
    with pytest.raises(ValueError, match="wind model"):
        validate_food_config(base | {"navigation": "wind"})
    with pytest.raises(ValueError, match="steering = brain"):
        validate_food_config(base | {"steering": "handmade"})


def test_wind_tunnel_gives_one_pulse_and_steady_wind():
    import math

    from fly_reembodiment.plume import WindTunnel

    tunnel = WindTunnel(math.pi, on_s=1.0, pulse_s=2.0, level=1.0)
    values = []
    for _ in range(250):  # 5 s at 20 ms
        values.append(tunnel.concentration(None))
        tunnel.step(0.02)
    assert max(values[:50]) == 0.0  # before the pulse
    assert values[100] > 0.99  # 1 s into the pulse
    assert values[200] < 0.01  # 1 s after it ends
    assert abs(tunnel.upwind_rad) < 1e-9 and tunnel.wind_from_rad == tunnel.upwind_rad
    with pytest.raises(ValueError):
        WindTunnel(0.0, rise_s=0.0)


def test_tunnel_walker_must_match_steering():
    import tomllib
    from pathlib import Path

    from fly_reembodiment.foraging import tunnel_navigator, validate_food_config

    toml = Path(__file__).resolve().parents[1] / "configs" / "food_brain.toml"
    base = tomllib.loads(toml.read_text(encoding="utf-8")) | {"navigation": "tunnel"}
    with pytest.raises(ValueError, match="tunnel_walker"):
        validate_food_config(base | {"tunnel_walker": "model"})  # steering is brain
    with pytest.raises(ValueError, match="tunnel_walker must"):
        validate_food_config(base | {"tunnel_walker": "fly"})
    assert tunnel_navigator(base | {"tunnel_walker": "random"})
    assert not tunnel_navigator(base | {"tunnel_walker": "brain"})
