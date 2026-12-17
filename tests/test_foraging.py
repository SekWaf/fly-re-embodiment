import json
import math
import tomllib
from itertools import pairwise
from pathlib import Path

import pandas as pd
import pytest

from fly_reembodiment.foraging import (
    BilateralOdorSteering,
    FoodPatch,
    odor_intensity,
    validate_food_config,
)

ROOT = Path(__file__).resolve().parents[1]


def test_odor_is_strongest_at_the_food_and_falls_with_distance():
    food = FoodPatch(3.0, -2.0)
    assert odor_intensity((3.0, -2.0, 0.5), food, 2.0) == pytest.approx(1.0)
    near = odor_intensity((4.0, -2.0, 0.0), food, 2.0)
    far = odor_intensity((9.0, -2.0, 0.0), food, 2.0)
    assert 1.0 > near > far > 0
    assert odor_intensity((2.0, -2.0, 0.0), food, 2.0) == pytest.approx(near)


def test_steering_turns_toward_the_stronger_side_and_is_straight_when_equal():
    dt = 0.02
    steer = BilateralOdorSteering()
    for _ in range(20):  # let the low-pass filter settle
        (left_drive, right_drive), contrast = steer.drive(0.51, 0.50, dt)
    assert contrast > 0 and left_drive < right_drive  # food on the left: turn left
    steer = BilateralOdorSteering()
    for _ in range(20):
        (left_drive, right_drive), _ = steer.drive(0.50, 0.51, dt)
    assert right_drive < left_drive
    steer = BilateralOdorSteering()
    assert steer.drive(0.5, 0.5, dt)[0] == (1.0, 1.0)


def test_steering_never_exceeds_the_reverse_limit():
    steer = BilateralOdorSteering(gain=1000.0, max_reverse=0.4)
    for _ in range(50):
        (left_drive, right_drive), _ = steer.drive(1.0, 0.1, 0.02)
    assert left_drive == pytest.approx(-0.4, abs=1e-6) and right_drive == 1.0
    steer.reset()
    assert steer.filtered == 0.0


@pytest.mark.parametrize(
    ("left", "right", "dt"),
    [(math.nan, 0.5, 0.02), (-0.1, 0.5, 0.02), (0.5, 0.5, 0.0)],
)
def test_steering_rejects_invalid_input(left, right, dt):
    with pytest.raises(ValueError):
        BilateralOdorSteering().drive(left, right, dt)


def test_food_config_is_valid_and_rejects_bad_values():
    config = tomllib.loads((ROOT / "configs/food.toml").read_text(encoding="utf-8"))
    assert len(validate_food_config(config)) == 3
    with pytest.raises(ValueError):
        validate_food_config(dict(config, foods_mm=[]))
    with pytest.raises(ValueError):
        validate_food_config(dict(config, coupling_s=0.00015))
    with pytest.raises(ValueError):
        validate_food_config(dict(config, reach_mm=0.0))


@pytest.mark.integration
def test_fly_walks_to_a_food_patch_ahead_and_to_the_left(tmp_path):
    from fly_reembodiment.foraging import run_food_seeking

    config = tomllib.loads((ROOT / "configs/food.toml").read_text(encoding="utf-8"))
    config.update(foods_mm=[[6.0, 2.5]], max_duration_s=2.0)
    metrics = run_food_seeking(config, tmp_path / "run")
    assert metrics["all_found"], metrics["found_events"]
    assert metrics["upright_fraction"] == 1.0
    assert metrics["neural_computation"] is False
    manifest = json.loads((tmp_path / "run" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["initial_yaw_rad"] == pytest.approx(0.0, abs=math.radians(0.1))


@pytest.mark.integration
def test_food_trial_can_keep_its_last_patch_until_the_time_limit(tmp_path):
    from fly_reembodiment.foraging import run_food_seeking

    config = tomllib.loads((ROOT / "configs/food.toml").read_text(encoding="utf-8"))
    config.update(foods_mm=[[1.0, 0.0]], max_duration_s=1.0, keep_last_patch=True)
    metrics = run_food_seeking(config, tmp_path / "run")
    assert metrics["all_found"]
    assert metrics["foods_found"] == 1
    assert metrics["found_events"][0]["time_s"] + config["eat_s"] < config["max_duration_s"]
    assert metrics["simulated_s"] == config["max_duration_s"]


@pytest.mark.parametrize("next_patch", [None, [6, 0]], ids=["empty", "next-patch"])
def test_portion_only_advances_on_complete_meals(tmp_path, monkeypatch, next_patch):
    import numpy as np

    from fly_reembodiment import foraging, physics, stride_geometry
    from fly_reembodiment.feeding import FeedingReadout, LabellumTasteSense
    from fly_reembodiment.interfaces import Observation
    from fly_reembodiment.motor import MeasuredSteeringReadout

    class StillBody:
        proboscis = True
        lowering = time = 0.0

        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def observe(self):
            return Observation(
                self.time,
                (0, 0, 1),
                0,
                1,
                antenna_left_mm=(0, 0, 1),
                antenna_right_mm=(0, 0, 1),
            )

        def feet_mm(self):
            return np.zeros((6, 3))

        def labellum_tip_mm(self):
            return 0, 0, 0.2 if math.isclose(self.time, 0.1) else 0.02

        def set_proboscis(self, extension):
            pass

        def set_lowering(self, level, pitch, tau):
            pass

        def advance(self, dt, drive):
            self.time += dt

    class TasteBrain:
        def __init__(self):
            self.readout_ids = ["feed"]
            self.metadata = {}

        def step(self, dt, stimulus):
            self.last_spike_counts = {"feed": int("sugar" in stimulus)}
            return {}

    sides = {"left": [], "right": []}
    steering = MeasuredSteeringReadout(sides, {"DNa01": sides, "DNa02": sides})
    parts = foraging.Parts(
        senses=[LabellumTasteSense(["sugar"], ["bitter"], touch_height_mm=0.06)],
        readouts=[steering, FeedingReadout(["feed"], 1)],
        steering=steering,
    )
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(physics, "FlyGymBody", StillBody)
    calibrated = []
    recorded = []
    monkeypatch.setattr(stride_geometry, "fit_reflected_strides", calibrated.append)
    monkeypatch.setattr(foraging, "make_parts", lambda *args: parts)
    monkeypatch.setattr(
        foraging, "make_brain", lambda *args, **kwargs: (TasteBrain(), {"steering_ids": sides})
    )
    monkeypatch.setattr(foraging, "plot_trace", lambda *args: None)
    config = tomllib.loads((ROOT / "configs/food_brain.toml").read_text(encoding="utf-8"))
    foods = [[0, 0]]
    if next_patch is not None:
        foods.append(next_patch)
    config.update(
        max_duration_s=1.3,
        foods_mm=foods,
        food_meals_per_patch=2,
        tarsal_feeding_approach=True,
        eating_rule="brain",
        cx_model={"search_standin": True},
        extra_parts=["fly_reembodiment.cx_model:factory"],
        motor_mapping="measured",
        reflected_stride_turns=True,
        proboscis=True,
        proboscis_anatomical_hinge=True,
        leg_sugar_brake={"factor": 0.2, "hold_s": 0.5},
        lower_on_sugar={"tibia_rad": -0.15},
        proboscis_leg_extension={"level": 1.0, "hold_s": 0.5},
    )
    output = tmp_path / "finite"

    def recording_body(**kwargs):
        body = StillBody(**kwargs)
        recorded.append(body)
        return body

    metrics = foraging.run_food_seeking(config, output, body_factory=recording_body)
    rows = [json.loads(line) for line in (output / "trace.jsonl").read_text().splitlines()]
    assert len(calibrated) == len(recorded) == 1 and calibrated[0] is not recorded[0]
    assert rows[5]["food_remaining_fraction"] == 1 and not rows[5]["eating"]
    empty = next(i for i, row in enumerate(rows) if row["food_patches_finished"] == 1)
    assert rows[empty - 1]["food_remaining_fraction"] == 0.5
    assert {r["food_index"] for r in rows[:empty]} == {0}
    assert metrics["verified_meals"] == 2 and len(rows) == 65
    assert metrics["all_eaten"] is (next_patch is None)
    assert metrics["food_bouts_remaining"] == ([0] if next_patch is None else [0, 2])
    assert all(
        not (r["labellum_on_food"] or r["feet_on_food"] or r["eating"]) for r in rows[empty:]
    )
    assert all(not r["spike_counts"]["feed"] for r in rows[empty:])
    if next_patch is None:
        assert all(r["food_remaining_fraction"] == 0 and not any(r["odor"]) for r in rows[empty:])
    else:
        assert all(r["food_index"] == 1 and r["food_mm"] == next_patch for r in rows[empty:])
        assert all(r["food_remaining_fraction"] == 1 and any(r["odor"]) for r in rows[empty:])


@pytest.mark.parametrize(
    "override",
    [
        "navigation_cx",
        "leg_sugar_brake",
        "tarsal_feeding_approach",
        "dn_drive_hz",
        "steer_lean",
        "feeding_manifest",
        "leg_taste",
        "orn_table",
    ],
)
def test_neural_control_rejects_external_behavior_overrides(override):
    config = tomllib.loads((ROOT / "configs/food_neural.toml").read_text(encoding="utf-8"))
    assert validate_food_config(config)
    with pytest.raises(ValueError, match=override):
        validate_food_config(config | {override: True})


def test_labellar_bristles_require_native_movable_mouth_and_valid_dose():
    config = tomllib.loads((ROOT / "configs/food_neural.toml").read_text(encoding="utf-8"))
    bristles = {"reach_mm": 0.025, "full_rate_hz": 60.0}
    with pytest.raises(ValueError, match="requires MaleCNS"):
        validate_food_config(config | {"native_labellar_bristles": bristles})
    native = config | {"connectome": "malecns-v1.0", "native_labellar_bristles": bristles}
    assert validate_food_config(native)
    with pytest.raises(ValueError, match="positive finite"):
        validate_food_config(native | {"native_labellar_bristles": bristles | {"reach_mm": -1}})
    floor_contact = {"native_labellar_floor_contact": True}
    with pytest.raises(ValueError, match="requires MaleCNS"):
        validate_food_config(config | floor_contact)
    assert validate_food_config(native | floor_contact)


@pytest.mark.parametrize("depression", [None, [0.22, 0.893]])
def test_malecns_applies_configured_depression_to_simulated_olfactory_receptors(monkeypatch, depression):
    from types import SimpleNamespace

    from fly_reembodiment.brain import malecns
    from fly_reembodiment.foraging import make_brain

    table = pd.DataFrame({"cell_type": ["ORN_DM1", "ORN_VM2", "DM1_lPN", None]}, index=["1", "2", "3", "4"])
    calls = []
    brain = SimpleNamespace(
        neuron_ids=("1", "3", "4"),
        set_depression=lambda ids, u, tau_s, *, label: calls.append((ids, u, tau_s)),
    )
    monkeypatch.setattr(malecns, "annotations", lambda _: table)
    monkeypatch.setattr(malecns, "circuit", lambda _: {"readout_ids": ["3"]})
    monkeypatch.setattr(malecns, "model", lambda *args, **kwargs: brain)

    config = {"connectome": "malecns-v1.0", "engine": "fast", "seed": 3, "orn_depression": depression}
    result, _ = make_brain(config, Path("unused"))

    assert result is brain
    assert calls == ([] if depression is None else [(["1"], *depression)])


@pytest.mark.parametrize("setting, expected", [(None, True), (False, False)])
def test_malecns_fills_in_under_traced_mouth_cells_by_default(monkeypatch, setting, expected):
    from types import SimpleNamespace

    from fly_reembodiment.brain import malecns
    from fly_reembodiment.foraging import make_brain

    seen = {}
    brain = SimpleNamespace(neuron_ids=())
    monkeypatch.setattr(malecns, "annotations", lambda _: None)
    monkeypatch.setattr(malecns, "circuit", lambda _: {"readout_ids": []})
    monkeypatch.setattr(malecns, "model", lambda *args, **kwargs: seen.update(kwargs) or brain)
    config = {"connectome": "malecns-v1.0", "engine": "fast", "seed": 3}
    if setting is not None:
        config["malecns_mirror_repair"] = setting
    make_brain(config, Path("unused"))
    assert seen["mirror_repair"] is expected


@pytest.mark.parametrize(
    "transport", ("off", "live", "carryover", "inlet_open", "inlet_closed", "inlet_no_swallow", "inlet_surfaces",
                  "inlet_timed"),
)
def test_neural_control_does_not_stop_or_reset_motor_readouts_at_a_meal(
    tmp_path, monkeypatch, transport
):
    import numpy as np

    from fly_reembodiment import foraging
    from fly_reembodiment.brain import malecns
    from fly_reembodiment.feeding import FeedingReadout, LabellumTasteSense
    from fly_reembodiment.interfaces import Observation
    from fly_reembodiment.motor import MeasuredSteeringReadout, WalkingCommandReadout
    from fly_reembodiment.parts import LegSweetReceptors
    from fly_reembodiment.pharynx import PharyngealMotorReadout
    from fly_reembodiment.proboscis import (
        LabellarAbductionReadout,
        NeckPitchReadout,
        ProboscisReadout,
    )

    carryover = transport == "carryover"
    use_transport = transport != "off"
    use_inlet = transport.startswith("inlet_")
    use_surfaces = transport == "inlet_surfaces"
    timed = transport == "inlet_timed"

    class Body:
        proboscis = True
        time = 0.0

        def __init__(self, **kwargs):
            self.commands = []

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def observe(self):
            return Observation(
                self.time,
                (0, 0, 1),
                0,
                1,
                antenna_left_mm=(0, 0, 1),
                antenna_right_mm=(0, 0, 1),
            )

        def labellum_tip_mm(self):
            if carryover and self.time > 0.485:
                return (5, 0, 0.02)
            return (0, 0, 0.091 if use_surfaces else 0.02)

        def feet_mm(self):
            return np.array([[0, 0, 0.02], *([[0, 3, 0.02]] * 5)])

        def set_proboscis(self, extension):
            self.commands.append(extension)
            self.proboscis_extension = extension

        def set_aim(self, head_yaw, head_pitch, mouth_yaw):
            assert head_yaw == mouth_yaw == 0
            self.neck_pitch_command_rad = head_pitch

        def set_labellar_abduction(self, activation):
            assert len(activation) == 2

        def labellar_inlet_geometry(self):
            x, y, z = self.labellum_tip_mm()
            if use_surfaces:
                z = 0.055
            half_gap = 0.0 if transport == "inlet_closed" else 0.015
            return {"edges_mm": [[x, y + half_gap, z], [x, y - half_gap, z]], "lateral_axis": [0, 1, 0]}

        def labellar_contact_geometry(self):
            return [
                {"center_mm": [0, y, 0.10], "axes_mm": [[0.04, 0, 0], [0, 0.04, 0], [0, 0, 0.05]]}
                for y in (-0.05, 0.05)
            ]

        def labellar_pose(self):
            return {"angles_rad": [0.0, 0.0], "inner_surface_mm": self.labellar_inlet_geometry()["edges_mm"]}

        def advance(self, dt, drive):
            self.time += dt

    class Brain:
        dt_s = 0.0001

        def __init__(self):
            self.readout_ids = ["extend", "pump", "walk", "neck_left", "neck_right"]
            if use_transport:
                self.readout_ids.append("fill")
            if use_inlet:
                self.readout_ids.extend(("mn7_left", "mn7_right"))
            self.metadata = {}
            self.stimuli = []

        def watch_spike_times(self, ids):
            self.watched = ids

        def step(self, dt, stimulus):
            self.stimuli.append(stimulus)
            sugar = "sugar" in stimulus
            sample = len(self.stimuli)
            compress = (4 <= sample <= 15 or sample >= 27) if carryover else sample >= 4
            self.last_spike_counts = {
                "extend": int(sugar),
                "pump": int(sugar and compress),
                "neck_left": int(sugar),
                "walk": 1,
            }
            if use_transport:
                fill = sample == 23 if carryover else sample <= 3 and transport != "inlet_no_swallow"
                self.last_spike_counts["fill"] = int(sugar and fill)
            if use_inlet:
                self.last_spike_counts["mn7_left"] = int(sugar and sample == 1)
            if timed:
                self.last_spike_times_s = {cell: (0.015,) * self.last_spike_counts[cell] for cell in self.watched}
            return {"walk": self.last_spike_counts["walk"] / dt}

    config = tomllib.loads((ROOT / "configs/food_neural.toml").read_text(encoding="utf-8"))
    sides = {"left": [], "right": []}
    steering = MeasuredSteeringReadout(sides, {"DNa01": sides, "DNa02": sides})
    speed = WalkingCommandReadout.for_native(["walk"], config)
    parts = foraging.Parts(
        senses=[
            LabellumTasteSense(["sugar"], ["bitter"], touch_height_mm=0.06, articulated_contact=use_surfaces),
            LegSweetReceptors({"lf": ["left_foot"], "rf": ["right_foot"]}, 50.0),
        ],
        readouts=[
            steering,
            speed,
            FeedingReadout(["pump"], 1, hold_s=0),
            ProboscisReadout(["extend"]),
            NeckPitchReadout(["neck_left", "neck_right"]),
        ],
        steering=steering,
        speed=speed,
    )
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(foraging, "make_parts", lambda *args: parts)
    brain = Brain()
    monkeypatch.setattr(
        foraging, "make_brain", lambda *args, **kw: (brain, {"steering_ids": sides})
    )
    monkeypatch.setattr(foraging, "plot_trace", lambda *args: None)
    config.update(
        navigation="odor",
        neural_neck_pitch=True,
        max_duration_s=1.2 if carryover else 0.8,
        foods_mm=[[0, 0], [5, 0]],
        food_meals_per_patch=1,
        reflected_stride_turns=False,
        record_feet_on_food=True,
    )
    if use_transport:
        from fly_reembodiment.pharynx import PharyngealStretchSense

        config.update(
            connectome="malecns-v1.0", native_pharyngeal_transport=True,
            native_pharyngeal_stretch_hz=60.0,
        )
        if timed:
            config["native_pharyngeal_spike_timing"] = True
        monkeypatch.setattr(malecns, "annotations", lambda _: None)
        monkeypatch.setattr(malecns, "circuit", lambda _: {"steering_ids": sides})
        parts.readouts.append(PharyngealMotorReadout(("fill",), ("pump",), spike_timing=timed))
        parts.senses.append(PharyngealStretchSense(("stretch",), 60.0))
    if use_inlet:
        config.update(native_labellar_abduction=True, native_labellar_inlet=True)
        parts.readouts.append(LabellarAbductionReadout((("mn7_left",), ("mn7_right",))))
    if use_surfaces:
        config.update(native_labellar_surface_contact=True)

    class Replay:
        def __init__(self):
            self.rows = []
            self.spikes = []

        def attach(self, body):
            assert body.time == 0

        def record_brain(self, observed_brain):
            assert len(self.spikes) == len(self.rows)
            self.spikes.append(observed_brain.last_spike_counts.copy())

    replay = Replay()
    output = tmp_path / "run"
    metrics = foraging.run_food_seeking(config, output, body_factory=Body, replay=replay)
    rows = [json.loads(line) for line in (output / "trace.jsonl").read_text().splitlines()]
    assert [row["spike_counts"] for row in rows] == replay.spikes
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["pump_readout"] == {"ids": ["pump"], "window_s": 0.2, "threshold": 1}
    assert manifest["speed_readout"] == {"ids": ["walk"]}
    assert manifest["config"]["native_motor_timing"] == "next_window"
    assert rows[0]["proboscis_extension"] == rows[0]["applied_neck_pitch_rad"] == 0
    for previous, row in pairwise(rows):
        assert row["proboscis_extension"] == round(previous["neural_motor"]["proboscis"], 4)
        assert row["applied_neck_pitch_rad"] == previous["neural_motor"]["neck_pitch_rad"]
        if use_transport:
            assert row["pharynx"]["fill_effort"] is bool(previous["spike_counts"]["fill"])
            assert row["pharynx"]["empty_effort"] is bool(previous["spike_counts"]["pump"])
        if use_inlet:
            assert row["labella"]["motor_activation"] == previous["neural_motor"]["labellar_abduction"]
    if use_transport:
        assert not any(rows[0]["pharynx"][action] for action in ("fill_effort", "empty_effort"))
    if use_inlet:
        assert rows[0]["neural_motor"]["labellar_abduction"][0] > 0
        assert rows[0]["labella"]["motor_activation"] == [0.0, 0.0]
    if transport in {"inlet_closed", "inlet_no_swallow"}:
        monkeypatch.syspath_prepend(str(ROOT / "scripts"))
        from analyze_pharyngeal_transport import audit_live

        assert sum(row["eating"] for row in rows) >= 20
        assert all(row["food_index"] == 0 for row in rows)
        assert metrics["food_bouts_remaining"] == [1, 1]
        assert audit_live(output)["bouts"] == []
        return
    handoff = next(i for i, row in enumerate(rows) if row["food_index"] == 1)
    assert handoff == 24
    assert all(row["labellum_on_food"] and not row["eating"] for row in rows[:3])
    assert metrics["food_bouts_remaining"] == ([0, 0] if carryover else [0, 1])
    assert all(row["decided_drive"][0] > 0 for row in rows if row["eating"])
    assert rows[handoff]["command_hz"] > rows[handoff - 1]["command_hz"]
    assert rows[handoff]["proboscis_extension"] > 0
    assert rows[handoff]["applied_neck_pitch_rad"] > 0
    assert brain.stimuli[0]["left_foot"] == 50.0 and "right_foot" not in brain.stimuli[0]
    assert "left_foot" not in brain.stimuli[handoff]
    if use_transport:
        monkeypatch.syspath_prepend(str(ROOT / "scripts"))
        from analyze_pharyngeal_transport import audit_live

        assert manifest["pharyngeal_motors"]["fill_ids"] == ["fill"]
        assert all(row["pharynx"]["swallowed"] == 0 for row in rows[:3])
        assert brain.stimuli[0].get("stretch", 0) == 0
        assert any(stimulus.get("stretch", 0) > 0 for stimulus in brain.stimuli)
        for previous, row, stimulus in zip(rows, rows[1:], brain.stimuli[1:]):
            expected = 60.0 * previous["pharynx"]["chamber"]
            assert row["pharyngeal_stretch_rate_hz"] == stimulus.get("stretch", 0) == expected
        evidence = audit_live(output)
        if timed:
            assert rows[0]["pharynx"]["motor_spikes_s"]["fill"] == [0.015]
            assert rows[0]["pharynx"]["chamber"] == 0
            assert rows[1]["pharynx"]["chamber"] == pytest.approx(0.005 / 0.091)
            assert rows[4]["pharynx"]["fill_active"] is True
            assert rows[4]["pharynx"]["fill_effort"] is False
            times = rows[0]["pharynx"]["motor_spikes_s"]
            times["fill"] = [0.01501]
            (output / "trace.jsonl").write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
            with pytest.raises(ValueError, match="Invalid pharyngeal motor spike times"):
                audit_live(output)
            times["fill"] = [0.015]
        assert evidence["swallowed_by_serving"] == pytest.approx(
            [metrics["pharyngeal_transport_chambers"]["swallowed"], 0]
        )
        if carryover:
            assert len(evidence["bouts"]) == 2
            assert evidence["transport_verified_bouts"] == 0
            assert not any(row["pharynx"]["swallowed"] for row in rows[:handoff])
            assert any(row["pharynx"]["swallowed"] for row in rows[handoff:])
            return
        assert sum(row["pharynx"]["swallowed"] for row in rows[3:handoff]) == pytest.approx(
            metrics["pharyngeal_transport_chambers"]["aspirated"]
        )
        assert metrics["pharyngeal_transport_chambers"]["swallowed"] > 0
        assert not rows[handoff]["pharynx"]["mouth_wet"]
        assert evidence["transport_verified_bouts"] == 1
        if use_surfaces:
            from find_food_test import verified_meal_times

            assert all(row["labellum_height_mm"] > 0.06 for row in rows)
            assert brain.stimuli[0]["sugar"] > 0 and "sugar" not in brain.stimuli[handoff]
            assert verified_meal_times(rows, config) == [rows[handoff - 20]["input_time_s"]]
            for lobe in rows[4]["pharynx"]["labellar_surfaces_mm"]["end"]:
                lobe["center_mm"][2] = 0.3
            assert verified_meal_times(rows, config) == []
            (output / "trace.jsonl").write_text(
                "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
            )
            with pytest.raises(ValueError, match="Recorded meals disagree"):
                audit_live(output)
            return
        if use_inlet:
            sample = next(row["pharynx"] for row in rows if row["pharynx"]["swallowed_from_serving"] > 0)
            sample["swallowed_from_serving"] += 0.01
            (output / "trace.jsonl").write_text(
                "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
            )
            with pytest.raises(ValueError, match="Swallow source disagrees"):
                audit_live(output)
            sample["swallowed_from_serving"] -= 0.01
        original_rate = rows[1]["pharyngeal_stretch_rate_hz"]
        rows[1]["pharyngeal_stretch_rate_hz"] = 60.0
        (output / "trace.jsonl").write_text(
            "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
        )
        with pytest.raises(ValueError, match="Pharyngeal stretch disagrees"):
            audit_live(output)
        rows[1]["pharyngeal_stretch_rate_hz"] = original_rate
        rows[1]["pharynx"]["contact_geometry_mm"]["end_height"] = 0.2
        (output / "trace.jsonl").write_text(
            "\n".join(json.dumps(row) for row in rows), encoding="utf-8"
        )
        with pytest.raises(ValueError, match="Mouth contact disagrees"):
            audit_live(output)
    else:
        assert "pharynx" not in rows[0]


class _StubBrain:
    """Synthetic stand-in for FlyWireBrain in unit tests only; not biological data."""

    def __init__(self, rates):
        self.rates = rates
        self.last_spike_counts = {}
        self.stimuli = []

    def step(self, duration_s, stimulus_rates_hz):
        self.stimuli.append(dict(stimulus_rates_hz))
        return dict(self.rates)


def _brain_steering(rates):
    from fly_reembodiment.foraging import BrainOdorSteering

    return BrainOdorSteering(
        _StubBrain(rates),
        input_ids={"left": ["1", "2"], "right": ["3"]},
        steering_ids={"left": ["10", "11"], "right": ["20", "21"]},
    )


def test_brain_steering_turns_toward_the_more_active_side_and_ignores_odor():
    steer = _brain_steering({"10": 60.0, "11": 10.0, "20": 0.0, "21": 0.0})
    for _ in range(20):
        (left_drive, right_drive), _ = steer.drive(0.2, 0.9, 0.02)  # odor stronger on the right
    assert left_drive < right_drive  # still turns left: only the neurons decide
    assert steer.steer_hz == [70.0, 0.0]
    steer = _brain_steering({"10": 0.0, "11": 0.0, "20": 0.0, "21": 0.0})
    assert steer.drive(0.5, 0.5, 0.02)[0] == (1.0, 1.0)


def test_brain_encoder_drives_each_antennas_neurons_log_compressed():
    steer = _brain_steering({"10": 0.0, "11": 0.0, "20": 0.0, "21": 0.0})
    steer.drive(1.0, 0.01, 0.02)
    stimulus = steer.brain.stimuli[-1]
    assert stimulus["1"] == stimulus["2"] == pytest.approx(150.0)
    assert stimulus["3"] == pytest.approx(50.0)
    assert steer.encode(0.0) == 0.0 and steer.encode(1e-4) == 0.0


class _RecordingBrain:
    """Stands in for FlyWireBrain; records the weight changes applied to it."""

    def __init__(self, dataset, ids, seed, codegen_target):
        self.changes = []

    def scale_all_weights(self, factors, *, label):
        self.changes.append(("all", label))

    def scale_connections(self, pairs, factor, *, label):
        self.changes.append(("pairs", label, factor, len(pairs)))


def _brain_config(**extra):
    config = tomllib.loads((ROOT / "configs/food_brain.toml").read_text(encoding="utf-8"))
    config["circuit"] = str(ROOT / config["circuit"])
    return {**config, **extra}


def test_brain_variants_are_applied_only_when_requested(monkeypatch):
    import fly_reembodiment.brain as brain_module
    from fly_reembodiment.brain import symmetry
    from fly_reembodiment.foraging import make_steering

    monkeypatch.setattr(brain_module, "FlyWireBrain", _RecordingBrain)
    monkeypatch.setattr(symmetry, "bilateral_balance_factors", lambda d: ([1.0], {}))
    monkeypatch.setattr(symmetry, "ipsilateral_orn_pairs", lambda d: [("1", "2")] * 3)

    plain, _ = make_steering(_brain_config(), Path("unused"))
    assert plain.brain.changes == []
    varied, _ = make_steering(_brain_config(brain_balance=True, ipsi_boost=1.4), Path("unused"))
    assert varied.brain.changes == [
        ("all", "bilateral type balance"),
        ("pairs", "ORN ipsi boost", 1.4, 3),
    ]
    with pytest.raises(ValueError, match="ipsi_boost"):
        make_steering(_brain_config(ipsi_boost=0.0), Path("unused"))


def test_antennal_lobe_variant_is_applied_only_when_requested(monkeypatch):
    import fly_reembodiment.brain as brain_module
    from fly_reembodiment.brain import antennal_lobe
    from fly_reembodiment.foraging import make_steering

    # Synthetic: one receptor neuron and one relay neuron, not biological data.
    table = pd.DataFrame(
        {"cell_class": ["olfactory", "ALPN"], "cell_type": ["ORN_DM1", "DM1_lPN"]},
        index=["orn", "pn"],
    )
    rows = pd.DataFrame({"pre": ["orn"], "post": ["pn"], "excitatory": [True], "synapses": [9]})
    monkeypatch.setattr(brain_module, "FlyWireBrain", _RecordingBrain)
    monkeypatch.setattr(antennal_lobe, "load_annotations", lambda d: table)
    monkeypatch.setattr(antennal_lobe, "load_rows", lambda d: rows)

    plain, _ = make_steering(_brain_config(antennal_lobe="source"), Path("unused"))
    assert plain.brain.changes == []
    cut, _ = make_steering(_brain_config(antennal_lobe="cut", receptor_factor=0.16), Path("unused"))
    assert cut.brain.changes == [("all", "antennal lobe cut, receptor output x0.16")]
    with pytest.raises(ValueError, match="variant"):
        make_steering(_brain_config(antennal_lobe="other"), Path("unused"))
    with pytest.raises(ValueError, match="receptor_factor"):
        make_steering(_brain_config(receptor_factor=0.0), Path("unused"))


def test_odor_cloud_has_a_sharp_edge_and_matches_the_plain_field_inside():
    food = FoodPatch(0.0, 0.0)
    plain = odor_intensity((1.0, 0.0), food, 2.0)
    inside = odor_intensity((1.0, 0.0), food, 2.0, 7.0, 0.3)
    assert inside == pytest.approx(plain, rel=1e-6)
    at_edge = odor_intensity((7.0, 0.0), food, 2.0, 7.0, 0.3)
    assert at_edge == pytest.approx(odor_intensity((7.0, 0.0), food, 2.0) / 2)
    assert odor_intensity((9.0, 0.0), food, 2.0, 7.0, 0.3) < at_edge / 100
    assert odor_intensity((100.0, 0.0), food, 2.0, 7.0, 0.3) == 0.0
    with pytest.raises(ValueError, match="go together"):
        validate_food_config({**_brain_config(), "odor_cloud_radius_mm": 7.0})


def test_hill_encoder_is_half_maximal_at_ec50():
    from fly_reembodiment.foraging import BrainOdorSteering

    ids = {"left": ["a"], "right": ["b"]}
    steering = BrainOdorSteering(None, ids, ids, 150.0, encoder="hill", ec50=0.05, hill=1.0)
    assert steering.encode(0.05) == pytest.approx(75.0)
    assert steering.encode(0.0) == 0.0
    with pytest.raises(ValueError, match="encoder"):
        BrainOdorSteering(None, ids, ids, encoder="other")


def test_dust_drives_the_grooming_inputs_until_grooming_clears_it():
    from fly_reembodiment.control import GroomingDecoder
    from fly_reembodiment.foraging import Dust

    # Synthetic IDs, not biological data.
    dust = Dust(["11"], GroomingDecoder(["22"], 5.0, 20.0, 0.05), [0.1], 200.0, 0.4)
    assert dust.stimulus(0.0, 0.02) == {}
    assert dust.stimulus(0.1, 0.02) == {"11": 200.0}
    assert dust.update({"22": 0.0}, 0.02) == 0.0 and dust.level == 1.0
    for _ in range(200):
        dust.update({"22": 100.0}, 0.02)
    assert dust.level == 0.0
    assert dust.stimulus(0.5, 0.02) == {}


def test_both_antennae_dust_manifest_covers_each_side_and_feeds_make_dust():
    import json

    from fly_reembodiment.foraging import make_dust

    path = ROOT / "configs/circuits/dust_jo_ce_both_v783.json"
    manifest = json.loads(path.read_text("utf-8"))
    ids = manifest["input_ids"]
    assert len(ids) == len(set(ids)) == sum(manifest["input_counts"].values())
    assert all(i.isdecimal() for i in ids)
    assert min(manifest["input_counts"].values()) > 100
    left_only = json.loads((ROOT / "configs/circuits/grooming_ce_v783.json").read_text("utf-8"))
    assert len(ids) > len(left_only["input_ids"])
    dust = make_dust(
        {"dust_times_s": [1.0], "groom_circuit": str(path), "groom_decoder_ids": ["22"]}
    )
    assert dust.input_ids == ids


def test_steering_lean_removes_a_proportional_left_bias():
    from dataclasses import replace

    # Synthetic rates: left fires twice the right; a lean of 1/3 makes that "straight".
    steer = _brain_steering({"10": 20.0, "11": 0.0, "20": 10.0, "21": 0.0})
    for _ in range(20):
        biased, _ = steer.drive(0.5, 0.5, 0.02)
    assert biased[0] < biased[1]
    steer = replace(_brain_steering({"10": 20.0, "11": 0.0, "20": 10.0, "21": 0.0}), lean=1 / 3)
    for _ in range(20):
        straight, _ = steer.drive(0.5, 0.5, 0.02)
    assert straight[0] == pytest.approx(straight[1])
    with pytest.raises(ValueError, match="lean"):
        replace(steer, lean=1.5)


def test_constant_dust_keeps_full_rate_until_cleared():
    from fly_reembodiment.control import GroomingDecoder
    from fly_reembodiment.foraging import Dust

    # Synthetic IDs, not biological data.
    dust = Dust(["11"], GroomingDecoder(["22"], 5.0, 20.0, 0.05), [0.1], 200.0, 0.4)
    dust.encoding = "constant"
    dust.stimulus(0.1, 0.02)
    dust.update({"22": 100.0}, 0.02)
    assert 0 < dust.level < 1
    assert dust.stimulus(0.12, 0.02) == {"11": 200.0}
    with pytest.raises(ValueError, match="encoding"):
        Dust(["11"], dust.decoder, [0.1], encoding="loud")


def test_dn_background_drive_reaches_only_the_steering_neurons():
    from fly_reembodiment.foraging import BrainOdorSteering

    class Brain(_StubBrain):
        def set_drive_weight(self, ids, weight_mV, *, label):
            self.drive_weight = (sorted(ids), weight_mV)
            return len(ids)

    brain = Brain({"10": 0.0, "11": 0.0, "20": 0.0, "21": 0.0})
    steer = BrainOdorSteering(
        brain,
        input_ids={"left": ["1"], "right": ["3"]},
        steering_ids={"left": ["10", "11"], "right": ["20", "21"]},
        dn_drive_hz=400.0,
    )
    assert brain.drive_weight == (["10", "11", "20", "21"], 2.0)
    steer.drive(0.5, 0.5, 0.02)
    assert all(brain.stimuli[-1][i] == 400.0 for i in ("10", "11", "20", "21"))
    with pytest.raises(ValueError, match="dn_drive_hz"):
        BrainOdorSteering(
            brain,
            input_ids={"left": ["1"], "right": ["3"]},
            steering_ids={"left": ["10"], "right": ["20"]},
            dn_drive_hz=-1.0,
        )


def test_plume_navigation_is_accepted_and_unknown_navigation_rejected():
    from fly_reembodiment.foraging import validate_food_config

    config = {
        "foods_mm": [[12.0, 6.0]],
        "coupling_s": 0.02,
        "max_duration_s": 1.0,
        "odor_length_mm": 2.0,
        "reach_mm": 1.3,
        "eat_s": 0.4,
        "contrast_tau_s": 0.08,
        "navigation": "plume",
    }
    assert validate_food_config(config)
    with pytest.raises(ValueError, match="navigation"):
        validate_food_config(config | {"navigation": "smell"})
