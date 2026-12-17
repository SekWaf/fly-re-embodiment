"""No-brain checks of registered layouts, plume reflection, decoder and scorer."""

import argparse
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from steer_pilot_run import (
    ARMS, BEARINGS, SEEDS, START_XY, START_YAW, plume_for, setup_imports, to_canonical,
    to_world, trial_name, trial_settings, trials,
)
from steer_pilot_score import field_sample, score


def check_geometry(seeds=SEEDS):
    import numpy as np

    from fly_reembodiment import foraging
    from fly_reembodiment.brain import malecns
    from fly_reembodiment.physics import FlyGymBody

    assert len(set(trials(seeds))) == 48
    for arm, seed, bearing in trials(seeds):
        config = trial_settings(arm, seed, bearing)
        matched = trial_settings("active", seed, bearing)
        expected = {"benchmark_arm", "odor_blind"} if arm == "blind" else (
            {"benchmark_arm"} if arm == "no-yaw" else set()
        )
        assert {k for k in config if config[k] != matched[k]} == expected
        food, = foraging.validate_food_config(config)
        local = to_canonical((food.x_mm, food.y_mm), bearing, point=True)
        np.testing.assert_allclose(local, (0.0, 12.0), rtol=0, atol=1e-12)
        assert config["wind_sense_hz"] == 0
        assert config["hunger_hours"] == config["taste_hunger_hours"] == 24
        assert config["max_duration_s"] / config["coupling_s"] == 400
    for seed in seeds:
        native = trial_settings("active", seed, "left")
        with FlyGymBody(seed=seed, render=False, vision=False, proboscis=native["proboscis"],
                        head_aim=native["neural_neck_pitch"],
                        anatomical_hinge=native["proboscis_anatomical_hinge"],
                        spawn_yaw_deg=native["spawn_yaw_deg"]) as body:
            pose = body.observe()
            assert math.dist(pose.position_mm[:2], START_XY) < 1e-9
            assert math.isclose(pose.yaw_rad, START_YAW, abs_tol=1e-9)

        def make(bearing):
            config = trial_settings("active", seed, bearing)
            food, = foraging.validate_food_config(config)
            return plume_for(config, food, 0, foraging.make_plume)

        plumes = {bearing: make(bearing) for bearing in BEARINGS}
        left, right = plumes["left"], plumes["right"]
        replicate = make("left")
        for _ in range(400):
            reference = field_sample(left.puffs, left.wind_from_rad, "left")
            for bearing, plume in plumes.items():
                np.testing.assert_array_equal(plume.canonical.puffs, left.canonical.puffs)
                recovered = to_canonical(plume.puffs.T, bearing, point=True)
                np.testing.assert_allclose(recovered, left.canonical.puffs.T[:2], rtol=0, atol=1e-13)
                np.testing.assert_array_equal(plume.puffs[:, 2], left.puffs[:, 2])
                np.testing.assert_allclose(
                    to_canonical((math.cos(plume.wind_from_rad), math.sin(plume.wind_from_rad)), bearing),
                    (math.cos(left.canonical.wind_from_rad), math.sin(left.canonical.wind_from_rad)),
                    rtol=0, atol=1e-15,
                )
                assert field_sample(plume.puffs, plume.wind_from_rad, bearing) == reference
            np.testing.assert_array_equal(replicate.puffs, left.puffs)
            for point in ((0.5, 0.3), (0.5, -0.3)):
                a = left.concentration(to_world(point, "left", point=True))
                b = right.concentration(to_world(point, "right", point=True))
                assert math.isclose(a, b, rel_tol=0, abs_tol=1e-13)
            for plume in (*plumes.values(), replicate):
                plume.step(0.02)
    dataset = Path(config["dataset_path"])
    annotations = malecns.annotations(dataset)
    dm1 = annotations.loc[annotations.cell_type.eq("ORN_DM1"), "side"].value_counts()
    assert dm1["left"] > 0 and dm1["right"] > 0
    print(f"48 matched settings and 4 x 400 plume samples checked. DM1 annotations L/R "
          f"{dm1['left']}/{dm1['right']}.")
    print("Plume replicate identical: True. Puff reflection and paired antenna queries checked.")


def check_decoder():
    from brain_food_benchmark import disconnected
    from fly_reembodiment.motor import MeasuredSteeringReadout, reflected_turn_drive
    from fly_reembodiment.pipeline import ReadoutContext

    ids = {"DNa01": {"left": ["a"], "right": ["b"]},
           "DNa02": {"left": ["c"], "right": ["d"]}}
    active = MeasuredSteeringReadout({}, ids)
    control = MeasuredSteeringReadout({}, ids)
    config = trial_settings("no-yaw", SEEDS[0], "left")
    for i in range(20):
        ctx = ReadoutContext(i * 0.02, 0.02, False, {})
        rates = {"a": 5, "b": 0, "c": 20, "d": 0}
        active_delta = active.read(rates, ctx)["turn_delta"]
        control_delta = disconnected(control, rates, ctx)["turn_delta"]
        assert control.filtered == active.filtered
        for forward in (0.0, 0.43):
            l, r = reflected_turn_drive(
                forward, control_delta, preserve_forward=True,
                stationary_yaw_curve=config["native_stationary_yaw_curve"],
            )
            assert l == r
    assert active_delta[0] != active_delta[1]
    print("Real benchmark disconnection left simulated drive exactly equal, with nonzero decoder yaw.")


def fixture_leg_input(i, enabled):
    from fly_reembodiment.leg_senses import LEG_NAMES

    if not enabled:
        return {"samples": None, "drive_hz": {name: [0, 0] for name in ("hook", "claw", "club", "touch")}}
    left_moves = i % 2 == 0
    contact = i % 2 == 1
    samples = {
        leg: {"angle_deg": 90, "rate_deg_s": 60 if leg == "rf" or (leg == "lf" and left_moves) else 0,
              "tarsus_contact": leg.endswith("f") and contact}
        for leg in LEG_NAMES
    }
    return {"samples": samples, "drive_hz": {
        "hook": [50 if left_moves else 0, 50], "club": [21 if left_moves else 0, 21],
        "claw": [2, 2], "touch": [280 if contact else 0] * 2,
    }}


def write_fixture(root, arm, seed, bearing, *, case="pass",
                  arms=ARMS, settings=trial_settings, leg_columns=()):
    active, blind, _ = arms
    config = settings(arm, seed, bearing)
    folder = root / trial_name(arm, seed, bearing)
    folder.mkdir(exist_ok=True)
    distance = 2.0 if arm == active else 0.0
    displacement = [(v - s) * distance / 12.0 for v, s in zip(config["foods_mm"][0], START_XY)]
    if case == "walk-only":
        displacement = [0.0, 0.0]
    sign = -1 if bearing == "right" and case != "same-turn" else 1
    yaw = sign * 0.6 if arm == active else 0.0
    manifest = {
        "status": "complete", "config": config, "initial_yaw_rad": START_YAW,
        "environment": {"source": {"tree_sha256": "synthetic-fixture"}},
        "metrics": {
            "simulated_s": 8, "neural_computation": False,
            "displacement_mm": displacement + [0.0],
        },
    }
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    wind = to_world((0.0, 1.0), bearing)
    with (folder / "trace.jsonl").open("w", encoding="utf-8") as stream:
        for i in range(400):
            alpha = (i + 1) / 400
            fraction = min((i + 1) / 50, 1) if case == "walking" else alpha
            x, y = [s + v * fraction for s, v in zip(START_XY, displacement)]
            if case == "walk-only":
                x, y = (START_XY[0] + math.sin(math.pi * alpha) * 2, START_XY[1])
                if i == 399:
                    x, y = START_XY
            odor = [0.0, 0.0] if arm == blind else ([0.1, 0.2] if bearing == "right" else [0.2, 0.1])
            dm1 = [1, 1] if arm == blind or case == "no-input" else [2, 2]
            if leg_columns and arm == arms[-1]:
                dm1 = [0, 0] if case == "no-off-receptor" else [1, 1]
                if case == "no-off-exposure":
                    odor = [0.0, 0.0]
            row = {
                "input_time_s": i * 0.02, "food_mm": config["foods_mm"][0],
                "wind_to_rad": math.radians(config["wind_to_deg"]),
                "plume_wind_from_rad": math.atan2(wind[1], wind[0]),
                "puffs": [[*to_world((0.25, 8.0), bearing, point=True), 0.4]],
                "odor": odor, "orn_spikes": [3, 3], "dm1_spikes": dm1,
                "position_mm": [x, y, 0.8], "yaw_rad": START_YAW + yaw * alpha,
                "drive": [0.4, 0.41] if case == "unequal-drive" else [0.4, 0.4],
                "decided_drive": [0.4, 0.4],
            }
            if leg_columns:
                enabled = config["leg_mechanosensation"]
                row["leg_input"] = leg_input = fixture_leg_input(i, enabled)
                row["leg_spikes"] = {name: [1, 2] for name in leg_columns}
                for name in ("hook", "club", "touch"):
                    row["leg_spikes"][name] = {
                        "silent-afferents": [0, 0], "swapped-spikes": [4, 2],
                    }.get(case, [2, 4] if enabled else [1, 3])
                if case == "silent-encoder":
                    leg_input["drive_hz"] = {name: [0, 0] for name in leg_input["drive_hz"]}
                if case == "no-leg-motion":
                    for sample in leg_input["samples"].values():
                        sample.update(rate_deg_s=10, tarsus_contact=False)
                    for name in ("hook", "club", "touch"):
                        leg_input["drive_hz"][name] = [0, 0]
                if case == "swapped-samples":
                    leg_input["samples"] = {("r" if leg[0] == "l" else "l") + leg[1:]: sample
                                            for leg, sample in leg_input["samples"].items()}
                if case == "off-drive":
                    leg_input["drive_hz"]["claw"] = [0, 1]
                if case == "missing-leg-input" and i == 0:
                    del row["leg_input"]["samples"]
                if case == "invalid-leg-spikes":
                    row["leg_spikes"][leg_columns[0]] = [1, -1]
            stream.write(json.dumps(row) + "\n")


def check_scores(root, *, arms=ARMS, seeds=SEEDS, settings=trial_settings, leg_columns=()):
    active, blind, other = arms
    leg_bindings = None
    if leg_columns:
        from fly_reembodiment.leg_senses import DRIVEN_TYPES, LEG_NAMES

        # One cell for each driven front-leg type, with one club subtype per side.
        leg_bindings = {leg: {typ: (f"{leg}:{typ}",) if leg.endswith("f") and typ not in
                              ("SNpp47", "SNpp56", "SNpp57", "SNpp60") else ()
                              for typ in DRIVEN_TYPES} for leg in LEG_NAMES}

    def write(key, case="pass"):
        write_fixture(root, *key, case=case, arms=arms, settings=settings, leg_columns=leg_columns)

    def evaluate():
        return score(root, fixture=True, arms=arms, seeds=seeds, settings=settings,
                     leg_columns=leg_columns, leg_bindings=leg_bindings)

    for key in trials(seeds, arms):
        write(key)
    good = evaluate()
    assert good["verdict"] == "PASS"
    if leg_columns:
        for name in leg_columns:
            group = good["groups"][f"{active}-left"][f"{name}_spikes"]
            left = 800 if name in ("hook", "club", "touch") else 400
            assert group["left"]["values"] == [left] * len(seeds)
            assert group["right"]["values"] == [2 * left] * len(seeds)
        assert good["input_checks"][f"{other}-left-left"]["exposed_dm1_spikes"]["values"] == [400] * 4
        assert good["groups"][f"{other}-left"]["DNa02_left_walking_hz"]["n"] == 0
        key = (active, seeds[0], "left")
        write(key, "walking")
        group = evaluate()["groups"][f"{active}-left"]
        assert group["walking_s"]["values"] == [1.0, 0.0, 0.0, 0.0]
        assert group["DNa02_left_walking_hz"]["values"] == [50.0, None, None, None]
        assert group["DNa02_right_walking_hz"]["values"] == [100.0, None, None, None]
        write(key)
    print("Fabricated traces: both-direction, both-control fixture PASS.")
    for case, arm, bearings in (
        ("same-turn", active, ("right",)),
        ("walk-only", active, BEARINGS),
        ("no-input", active, ("left",)),
    ):
        changed = [(arm, seed, bearing) for seed in seeds for bearing in bearings]
        for key in changed:
            write(key, case)
        result = evaluate()
        assert result["verdict"] == "FAIL", case
        if case == "same-turn":
            assert result["yaw_checks"] == {"left": True, "right": False}
        if case == "walk-only":
            assert all(not control["pass"] for control in result["progress_checks"].values())
            assert result["groups"][f"{active}-left"]["path_length_mm"]["mean"] > 0
        if case == "no-input":
            assert not result["input_checks"][f"{active}-left-left"]["pass"]
            if leg_columns:
                assert result["behavior"] == "UNREADABLE" and result["yaw_checks"] is None
        for key in changed:
            write(key)
        print(f"Fabricated traces: {case} fixture FAIL.")
    if leg_columns:
        key = (blind, seeds[0], "behind")
        write(key, "silent-afferents")
        assert evaluate()["leg_input_checks"][f"{blind}-behind-left-hook"]["seeds_with_spike_excess"] == 3
        assert evaluate()["verdict"] == "PASS"
        write(key)
        for case, arm, check, count in (
            ("silent-encoder", active, "left-hook", 1),
            ("no-leg-motion", active, "left-hook", 1),
            ("silent-afferents", blind, "left-hook", 2),
            ("swapped-samples", blind, "left-hook", 1),
            ("swapped-spikes", blind, "right-hook", 2),
            ("off-drive", other, "right-claw", 1),
            ("no-off-receptor", other, "left", 1),
            ("no-off-exposure", other, "left", 1),
        ):
            for seed in seeds[:count]:
                write((arm, seed, "left"), case)
            result = evaluate()
            assert result["verdict"] == "FAIL" and result["behavior"] == "UNREADABLE", case
            assert result["yaw_checks"] is None and result["progress_checks"] is None
            checks = "input_checks" if case.startswith("no-off") else "leg_input_checks"
            assert not result[checks][f"{arm}-left-{check}"]["pass"], case
            for seed in seeds[:count]:
                write((arm, seed, "left"))
            print(f"Fabricated traces: {case} fixture withholds movement verdicts.")
        write(key, "missing-leg-input")
        try:
            evaluate()
        except ValueError as error:
            assert "Invalid leg telemetry" in str(error) and "samples" in str(error)
            print("Fabricated traces: missing leg telemetry rejected.")
        else:
            raise AssertionError("Expected rejection of missing leg telemetry")
        write(key)
    write((other, seeds[0], "left"), "unequal-drive")
    if other == "no-yaw":
        expected_error = "Invalid drive"
    else:
        assert evaluate()["verdict"] == "PASS"  # Legs off retains neural yaw.
        write((other, seeds[0], "left"), "invalid-leg-spikes")
        expected_error = f"Invalid {leg_columns[0]} spike counts"
    try:
        evaluate()
    except ValueError as error:
        assert expected_error in str(error)
        print(f"Fabricated traces: {expected_error} rejected.")
    else:
        raise AssertionError(f"Expected {expected_error}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-only", action="store_true")
    args = parser.parse_args()
    os.environ["FLY_BRAIN_SLOTS"] = "0"
    setup_imports()
    check_geometry()
    check_decoder()
    if not args.geometry_only:
        with TemporaryDirectory(prefix="steer-pilot-fixtures-") as folder:
            check_scores(Path(folder))
    print("No-brain checks passed. Brain simulations started: 0.")


if __name__ == "__main__":
    main()
