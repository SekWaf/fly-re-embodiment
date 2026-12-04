"""Feeding parts on synthetic brains and bodies (no real neuron IDs, no whole brain)."""

from types import SimpleNamespace

import numpy as np
import pytest

from fly_reembodiment.feeding import (
    FeedingReadout,
    LabellarBristleSense,
    LabellumTasteSense,
    SpeedReadout,
    StopReadout,
    StopStandIn,
    TarsalFeedingApproach,
    load_manifest,
)
from fly_reembodiment.foraging import FoodPatch
from fly_reembodiment.pipeline import StepContext, merge_stimuli


class _Body:
    """Only what labellum_mm needs: a fixed labellum position."""

    def __init__(self, x, y):
        self._haustellum_index = 0
        self.fly = type("F", (), {"name": "fly"})()
        self.sim = type("S", (), {"get_body_positions": lambda s, name: np.array([[x, y, 0.9]])})()


def _ctx(body=None, food=None, **kw):
    return StepContext(**({"t": 0.0, "dt": 0.02, "obs": None, "body": body, "food": food} | kw))


def test_manifest_has_the_groups_and_candidates_follow_the_rule():
    m = load_manifest()
    assert len(m["sugar_ids"]) == 57 and len(m["bitter_ids"]) == 42
    assert len(m["mn9_ids"]) == 2 and m["walk_off_candidates"]
    assert set(m["walking_dn_ids"]) >= {"DNa01", "DNa02", "DNp09", "DNg97"}
    assert all(c["synapses_to_P9_oDN1"] >= 100 for c in m["walk_off_candidates"].values())


def test_taste_needs_contact_and_picks_sugar_bitter_or_both():
    sense = LabellumTasteSense(["s1", "s2"], ["b1"])
    food = FoodPatch(0.0, 0.0, 0.8)
    assert sense.stimulus(_ctx(_Body(2.0, 0.0), food)) == {}
    assert sense.row()["labellum_on_food"] is False
    ctx = _ctx(_Body(0.5, 0.0), food)
    assert sense.stimulus(ctx) == {"s1": 50.0, "s2": 50.0} and ctx.extra["labellum_on_food"]
    sense.tastant = "bitter"
    assert sense.stimulus(ctx) == {"b1": 40.0}
    sense.tastant = "both"
    assert set(sense.stimulus(ctx)) == {"s1", "s2", "b1"}
    sense.tastant = "none"
    assert sense.stimulus(ctx) == {}
    sense.tastant = "salt"
    with pytest.raises(ValueError):
        sense.stimulus(ctx)
    assert sense.provenance.kind == "hand-made"


def test_taste_ids_do_not_clash_with_smell_when_merged():
    rates = LabellumTasteSense(["s"], ["b"]).stimulus(_ctx(_Body(0, 0), FoodPatch(0, 0)))
    with pytest.raises(ValueError):
        merge_stimuli([("smell", {"s": 1.0}), ("taste", rates)], exclusive=("smell",))


def test_depleted_patch_gives_no_taste_even_under_the_mouth():
    sense = LabellumTasteSense(["s"], ["b"])
    ctx = _ctx(_Body(0, 0), FoodPatch(0, 0), extra={"food_available": False})
    assert sense.stimulus(ctx) == {}
    assert ctx.extra["labellum_on_food"] is False
    assert sense.row()["labellum_distance_mm"] == 0


def test_labellar_bristles_respond_to_local_clearance_without_food():
    sense = LabellarBristleSense((("left",), ("right",)), reach_mm=0.025, full_rate_hz=60)
    clearance = (-0.018, 0.0)

    def ground_clearance(reach):
        assert reach == 0.025
        return clearance

    body = SimpleNamespace(labellar_ground_clearance_mm=ground_clearance)
    assert sense.stimulus(_ctx(body, object(), extra={"food_available": False})) == {"left": 60}
    assert sense.stimulus(_ctx(body, FoodPatch(0, 0))) == {"left": 60}
    clearance = (-0.003, 0.010)
    assert 0 < sense.stimulus(_ctx(body))["left"] < 60
    clearance = (0.001, -0.021)
    assert sense.stimulus(_ctx(body)) == {"right": 60}
    assert sense.row()["labellar_bristles"]["clearance_mm"] == clearance
    clearance = (0.005, 0.005)
    assert sense.stimulus(_ctx(body)) == {}


def test_feeding_approach_uses_only_sweet_contact_and_remembers_it():
    approach = TarsalFeedingApproach()
    contacts = np.array([[0.9, -1.1], [1.1, -0.9]])
    approach.feel(0.0, (0, 0, 1), 0, contacts, sweet=False)
    assert approach.bearing is None
    approach.feel(0.02, (0, 0, 1), 0, contacts, sweet=True)
    assert approach.bearing == pytest.approx(-np.pi / 4)
    approach.feel(0.04, (0, -1, 1), 0, np.empty((0, 2)), sweet=True)
    assert approach.bearing == pytest.approx(0)
    assert approach.forward > 0
    approach.taste(0.04, sweet_contact=True)
    approach.feel(0.06, (0, -1, 1), 0, np.empty((0, 2)), sweet=True)
    assert approach.holding(0.06) and approach.bearing is None
    approach.feel(5.1, (0, -1, 1), 0, np.empty((0, 2)), sweet=True)
    assert approach.bearing is None and approach.waypoint is None


def test_feeding_fires_at_threshold_holds_then_releases_and_resets():
    readout = FeedingReadout(["m1", "m2"], threshold=3, window_s=0.1, hold_s=0.1)
    dt, t, log = 0.02, 0.0, []
    counts = [0, 0, 1, 1, 1] + [0] * 12  # 3 spikes inside 5 steps = 0.1 s
    for c in counts:
        ctx = _ctx(t=t, dt=dt, extra={"spike_counts": {"m1": c, "m2": 0, "other": 9}})
        log.append(readout.read({}, ctx)["eat"])
        t += dt
    assert log[:4] == [False, False, False, False]
    assert log[4] is True and log[5] is True and log[-1] is False
    assert readout.row()["feeding_window_spikes"] == 0
    readout.reset()
    assert readout.eating is False and readout.spikes == 0


def test_feeding_ignores_spikes_of_other_neurons_and_validates():
    readout = FeedingReadout(["m"], threshold=1)
    ctx = _ctx(extra={"spike_counts": {"x": 50}})
    assert readout.read({}, ctx) == {"eat": False}
    for bad in ({"ids": [], "threshold": 1}, {"ids": ["m"], "threshold": 0}):
        with pytest.raises(ValueError):
            FeedingReadout(**bad)


def test_stop_stand_in_follows_eating_and_is_labelled():
    stop = StopStandIn()
    assert stop.read({}, _ctx(eating=True)) == {"stop": True}
    assert stop.read({}, _ctx(eating=False)) == {"stop": False}
    assert stop.provenance.kind == "stand-in"


def test_stop_readout_needs_a_sustained_walk_off_rate():
    stop = StopReadout(["a", "b"], threshold_hz=10.0, tau_s=0.05)
    assert stop.read({"a": 0.0, "b": 0.0}, _ctx())["stop"] is False
    for _ in range(30):
        out = stop.read({"a": 40.0, "b": 20.0}, _ctx())
    assert out["stop"] is True
    stop.reset()
    assert stop.filtered == 0.0 and stop.provenance.kind == "brain"


def test_speed_follows_walking_neuron_rate_within_limits():
    speed = SpeedReadout(["d"], rest_hz=20.0, floor=0.3, ceiling=1.5, tau_s=0.05)
    for _ in range(40):
        low = speed.read({"d": 2.0}, _ctx())["forward"]
    assert low == pytest.approx(0.3)
    for _ in range(40):
        high = speed.read({"d": 60.0}, _ctx())["forward"]
    assert high == pytest.approx(1.5)
    for _ in range(80):
        mid = speed.read({"d": 20.0}, _ctx())["forward"]
    assert mid == pytest.approx(1.0, abs=0.02)
    with pytest.raises(ValueError):
        SpeedReadout(["d"], rest_hz=0.0)


def test_make_feeding_parts_uses_the_calibrated_threshold_and_no_speed_part():
    from fly_reembodiment.feeding import PROBOSCIS_THRESHOLD, make_feeding_parts

    parts = make_feeding_parts()
    assert set(parts) == {"sense", "eat", "stop"}
    assert parts["eat"].threshold == PROBOSCIS_THRESHOLD == 3 and len(parts["eat"].ids) == 24
    assert parts["stop"].provenance.kind == "stand-in"


def test_measured_feeding_reach_counts_an_extended_mouth_near_the_edge():
    """Corrales-Carvajal 2016: real flies feed with the head centre up to 1 mm outside the food
    patch edge. With ``head_reach_mm`` the mouth counts as on the food when the proboscis is
    extended and the head centre is that near; without it only the tip itself counts."""
    from types import SimpleNamespace

    import numpy as np

    from fly_reembodiment.feeding import LabellumTasteSense
    from fly_reembodiment.foraging import FoodPatch

    body = SimpleNamespace(
        proboscis=True,
        proboscis_extension=1.0,
        labellum_tip_mm=lambda: np.array([3.0, 0.0, 0.3]),  # 2.2 mm from the patch edge
        head_centre_mm=lambda: np.array([2.9, 0.0, 1.0]),
    )
    ctx = SimpleNamespace(body=body, food=FoodPatch(0.0, 0.0, 0.8), extra={})
    strict = LabellumTasteSense([1], [2], touch_height_mm=0.7)
    reach = LabellumTasteSense([1], [2], touch_height_mm=0.7, head_reach_mm=1.0)
    assert not strict.contact(ctx) and not reach.contact(ctx)  # head 2.1 mm out: too far
    body.head_centre_mm = lambda: np.array([1.7, 0.0, 1.0])  # 0.9 mm outside the edge
    assert not strict.contact(ctx) and reach.contact(ctx)
    assert reach.row()["head_distance_mm"] == 1.7
    body.proboscis_extension = 0.2  # mouth not extended: no reach
    assert not reach.contact(ctx)
    assert reach.provenance.kind == "measured" and "Corrales-Carvajal" in reach.provenance.source
