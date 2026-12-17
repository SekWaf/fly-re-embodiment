"""No-brain tests for the anchor formula and Stage C decision rules."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import anchor
import walk
from score import COMMAND_IDS, score_or_invalid
from support import COMMAND, HERE, HOLD_SEEDS, LEG_MANIFEST, RRN, SIDES, load_json, model_source, stats, write_json
from walk import ARMS, BEARINGS, SEEDS, leg, pilot, trial_settings, trials

from steer_pilot_smoke import check_geometry, write_fixture

CURVE = {"actuator_drive": [0.0, 0.1, 0.2128, 0.35, 0.43],
         "speed_mm_s": [0.0, 0.7, 2.62, 7.3, 8.8]}
C_ANCHOR = 3.0


class Formula(unittest.TestCase):
    def test_native_decoder(self):
        from fly_reembodiment.motor import WalkingCommandReadout
        from fly_reembodiment.pipeline import ReadoutContext

        ids = [cell for pair in COMMAND.values() for cell in pair.values()]
        curves = anchor.decoder_config(CURVE, C_ANCHOR)
        config = {"base_drive": anchor.BASE_DRIVE} | curves
        want = float(np.interp(7.0, CURVE["speed_mm_s"], CURVE["actuator_drive"]))
        requests = []
        for hz in (C_ANCHOR, 2 * C_ANCHOR):
            readout = WalkingCommandReadout.for_native(ids, config)
            for tick in range(200):
                request = readout.read(dict.fromkeys(ids, hz), ReadoutContext(tick * .02, .02, False, {}))["forward"]
            requests.append(request)
        self.assertAlmostEqual(requests[0], want, delta=0.01 * want)
        resulting_speed = np.interp(requests[0], CURVE["actuator_drive"], CURVE["speed_mm_s"])
        self.assertAlmostEqual(resulting_speed, 7.0, delta=0.07)
        self.assertLessEqual(requests[1], CURVE["actuator_drive"][-1] + 1e-12)
        limit_speed = np.interp(requests[1], CURVE["actuator_drive"], CURVE["speed_mm_s"])
        self.assertAlmostEqual(limit_speed, CURVE["speed_mm_s"][-1])

    def test_anchor_input_gates(self):
        from body_curve import DRIVES, DT, DURATION, SEEDS as BODY_SEEDS, SETTLE, extend_curve, sources

        with TemporaryDirectory(dir=HERE) as directory:
            root = Path(directory)
            path = root / "body_curve.json"
            original = load_json(LEG_MANIFEST)["config"]["native_forward_curve"]
            body = {"stage": "A", "seeds": list(BODY_SEEDS), "duration_s": DURATION,
                    "settle_s": SETTLE, "coupling_s": DT, "provenance": sources(), "original_curve": original,
                    "model_source_sha256": model_source()}

            def body_speeds(slope):
                measurements = [{"drive": drive, "speed_mm_s": stats([drive * slope] * 3)} for drive in DRIVES]
                curve = extend_curve(original, measurements)
                write_json(path, body | {"measurements": measurements, "native_forward_curve": curve})

            body_speeds(10)
            with self.assertRaisesRegex(ValueError, "below 7"):
                anchor.compute(path, root)
            self.assertFalse((root / "anchor.json").exists())
            body_speeds(25)
            cells = {name: {side: [cell] for side, cell in pair.items()}
                     for name, pair in (COMMAND | {"RRN": RRN}).items()}

            def hold_spikes(count):
                for seed in HOLD_SEEDS:
                    counts = {name: dict.fromkeys(SIDES, 6 if name != "RRN" else count) for name in cells}
                    write_json(root / f"{seed}.json", {"seed": seed, "hz": 11.8, "duration_s": 2,
                               "smell": "none", "odor_level": 0, "cells": cells, "spike_counts": counts,
                               "sources": anchor.hold_sources(), "model_source_sha256": model_source()})

            hold_spikes(2)
            with self.assertRaisesRegex(ValueError, "Roadrunner input gate failed"):
                anchor.compute(path, root)
            self.assertFalse((root / "anchor.json").exists())
            hold_spikes(24)
            result = anchor.compute(path, root)
            self.assertEqual(result["C_anchor"], C_ANCHOR)
            self.assertEqual(result["stage_b_rrn_by_side"]["left"]["mean"], 12)
            out = root / "anchor.json"
            anchor.freeze(out, result)
            anchor.freeze(out, result)
            self.assertEqual(anchor.read_frozen(out)["C_anchor"], C_ANCHOR)


class WalkingScore(unittest.TestCase):
    def test_settings(self):
        from fly_reembodiment.foraging import validate_food_config

        configured = {"decoder_config": anchor.decoder_config(CURVE, C_ANCHOR)}
        for arm, seed, bearing in trials():
            config = trial_settings(arm, seed, bearing, configured)
            active = trial_settings("active", seed, bearing, configured)
            differences = {key for key, value in config.items() if active[key] != value}
            self.assertEqual(differences, {"blind": {"benchmark_arm", "odor_blind"},
                             "no_yaw": {"benchmark_arm"}, "active": set()}[arm])
            self.assertTrue(config["leg_mechanosensation"])
            validate_food_config(config)
        check_geometry(SEEDS)

    def test_synthetic_decisions(self):
        from fly_reembodiment.leg_senses import DRIVEN_TYPES, LEG_NAMES
        from fly_reembodiment.motor import WalkingCommandReadout
        from fly_reembodiment.pipeline import ReadoutContext

        bindings = {limb: {kind: (f"{limb}:{kind}",) if limb.endswith("f") and kind not in
                           ("SNpp47", "SNpp56", "SNpp57", "SNpp60") else () for kind in DRIVEN_TYPES}
                    for limb in LEG_NAMES}
        configured = {"decoder_config": anchor.decoder_config(CURVE, C_ANCHOR),
                      "C_anchor": C_ANCHOR, "S_end": CURVE["speed_mm_s"][-1]}

        def settings(arm, seed, bearing):
            return trial_settings(arm, seed, bearing, configured)

        with TemporaryDirectory(dir=HERE) as directory:
            root = Path(directory)

            def write(key, case="pass"):
                inherited_case = {"same_sign": "same-turn", "speed_only": "walk-only"}.get(case, "pass")
                write_fixture(root, *key, case=inherited_case, arms=ARMS, settings=settings,
                              leg_columns=leg.SPIKE_COLUMNS)
                arm, seed, bearing = key
                config = settings(*key)
                dt = config["coupling_s"]
                decoder = WalkingCommandReadout.for_native(COMMAND_IDS, config)
                applied = [0.0, 0.0]
                path = root / pilot.trial_name(*key) / "trace.jsonl"
                rows = [json.loads(line) for line in path.read_bytes().splitlines()]
                for index, row in enumerate(rows):
                    counts = dict.fromkeys(COMMAND_IDS, int(index == 1))
                    rates = {cell: count / dt for cell, count in counts.items()}
                    request = decoder.read(rates, ReadoutContext(index * dt, dt, False, counts))["forward"]
                    decided = [0.0, 0.0] if case == "wrong_drive" else [request, request]
                    rrn_windows = 48 + SEEDS.index(seed) + BEARINGS.index(bearing)
                    row.update(command_hz_exact=decoder.filtered, forward_request=request, labellum_on_sugar=False,
                               roadrunner_spikes=[int(index < rrn_windows)] * 2, body_qpos=[0, 0, 1],
                               spike_counts=counts, neural_motor={"forward": request, "turn_delta": [0.0, 0.0]},
                               drive=applied, decided_drive=decided)
                    applied = decided
                    if arm == "no_yaw":
                        row["dm1_spikes"] = [2, 2]
                    if case == "no_odor":
                        row["dm1_spikes"] = [1, 1]
                    elif case == "no_rrn":
                        row["roadrunner_spikes"] = [0, 0]
                    elif case == "no_leg":
                        row["leg_spikes"]["touch"] = [0, 0]
                    elif case == "noncoincident_touch":
                        row["leg_spikes"]["touch"] = [0, 0] if index % 2 else [4, 8]
                    elif case in ("blind_exposure", "malformed_blind_exposure") and index == 0:
                        row["odor"][0] = 0.2 if case == "blind_exposure" else -0.2
                    elif case == "speed_only" and arm != "active":
                        row["position_mm"][:2] = pilot.START_XY
                path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

            def evaluate():
                return score_or_invalid(root, configured, fixture=True, leg_bindings=bindings)

            for key in trials():
                write(key)
            result = evaluate()
            self.assertEqual(result["verdict"], "PASS", result.get("reason"))
            self.assertEqual(result["groups"]["active-left"]["saturated_window_fraction"], stats([3 / 400] * 4))
            self.assertEqual(result["roadrunner_input_checks"]["active-left"]["within_seed_bearing_means"],
                             stats((49.5 + i) / 8 for i in range(4)))
            for progress in result["active_radial_progress_mm"]["values"]:
                self.assertAlmostEqual(progress, 2.0)
            print("Synthetic PASS fixture passed.", flush=True)
            for case, affected, check in (
                ("same_sign", [("active", seed, "right") for seed in SEEDS], "yaw_checks"),
                ("speed_only", list(trials()), "progress_checks"),
                ("no_leg", [("active", seed, "left") for seed in SEEDS], "leg_input_checks"),
                ("noncoincident_touch", [("active", seed, "left") for seed in SEEDS], "leg_input_checks"),
                ("no_odor", [("active", seed, "left") for seed in SEEDS], "input_checks"),
                ("blind_exposure", [("blind", SEEDS[0], "behind")], "input_checks"),
                ("no_rrn", [("active", seed, b) for seed in SEEDS for b in BEARINGS], "roadrunner_input_checks"),
            ):
                with self.subTest(case=case):
                    for key in affected:
                        write(key, case)
                    report = evaluate()
                    self.assertEqual(report["verdict"], "FAIL", report.get("reason"))
                    if case == "same_sign":
                        self.assertEqual(report[check], {"left": True, "right": False})
                    else:
                        self.assertTrue(any(not entry["pass"] for entry in report[check].values()))
                    if case == "speed_only":
                        self.assertTrue(all(report["yaw_checks"].values()))
                        self.assertGreater(report["groups"]["active-left"]["path_length_mm"]["mean"], 1)
                    if case == "noncoincident_touch":
                        touch = report[check]["active-left-left-touch"]
                        self.assertEqual(report["behavior"], "UNREADABLE")
                        self.assertEqual(touch["spikes"]["values"], [800] * 4)
                        self.assertEqual(touch["coincident_spikes"]["values"], [0] * 4)
                        self.assertFalse(touch["pass"])
                    if case == "blind_exposure":
                        self.assertEqual(report["behavior"], "UNREADABLE")
                        self.assertFalse(report[check]["blind-behind-left"]["pass"])
                        self.assertIsNone(report["yaw_checks"])
                    for key in affected:
                        write(key)
                    print(f"Synthetic {case} fixture failed the intended gate.", flush=True)
            for case, key, reason in (
                ("wrong_drive", ("no_yaw", SEEDS[0], "left"), "Walking-command replay mismatch"),
                ("malformed_blind_exposure", ("blind", SEEDS[0], "behind"), "Invalid sample"),
            ):
                with self.subTest(case=case):
                    write(key, case)
                    report = evaluate()
                    self.assertEqual(report["verdict"], "INVALID")
                    self.assertIn(reason, report["reason"])
                    write(key)
                    print(f"Synthetic {case} fixture was INVALID.", flush=True)
            (root / pilot.trial_name("active", SEEDS[0], "left") / "trace.jsonl").unlink()
            self.assertEqual(evaluate()["verdict"], "INVALID")
            print("Synthetic missing-trial fixture was INVALID.", flush=True)


class RegisteredAnchor(unittest.TestCase):
    def test_requires_canonical_anchor_and_matching_copy(self):
        with TemporaryDirectory(dir=HERE) as directory:
            root = Path(directory)
            results = root / "results"
            canonical = results / "anchor.json"
            plan_copy = root / "anchor.json"
            alternate = root / "alternate/anchor.json"
            data = {"kind": "REGISTERED", "provenance": anchor.PROVENANCE,
                    "decoder_config": anchor.decoder_config(CURVE, C_ANCHOR),
                    "native_forward_curve": CURVE, "C_anchor": C_ANCHOR}
            for path in (canonical, plan_copy, alternate):
                anchor.freeze(path, data)
            with patch.object(walk, "HERE", root), patch.object(walk, "RESULTS", results):
                self.assertEqual(walk.read_anchor(canonical, smoke=False), data)
                with self.assertRaisesRegex(ValueError, "requires the canonical"):
                    walk.read_anchor(alternate, smoke=False)
                plan_pin = plan_copy.with_suffix(".sha256")
                plan_pin.write_text("0" * 64, encoding="ascii")
                with self.assertRaisesRegex(ValueError, "pin differs"):
                    walk.read_anchor(canonical, smoke=False)
                plan_pin.write_bytes(canonical.with_suffix(".sha256").read_bytes())
                plan_copy.write_bytes(canonical.read_bytes() + b"\n")
                with self.assertRaisesRegex(ValueError, "anchor or pin differs"):
                    walk.read_anchor(canonical, smoke=False)


class Queue(unittest.TestCase):
    def test_clean_and_resume(self):
        import queue_runner as queue

        with TemporaryDirectory(dir=HERE) as directory:
            root = Path(directory)
            results = root / "results"
            results.mkdir()
            unknown = results / "unrelated.txt"
            unknown.touch()
            with (patch.object(queue, "HERE", root), patch.object(queue, "RESULTS", results),
                  patch.object(queue, "MARKER", results / "registration.json")):
                with self.assertRaisesRegex(ValueError, "clean results"):
                    queue.prepare(False, {"plan": "original"})
                unknown.unlink()
                queue.prepare(False, {"plan": "original"})
                queue.prepare(True, {"plan": "original"})
                with self.assertRaisesRegex(ValueError, "same pinned plan"):
                    queue.prepare(True, {"plan": "changed"})
                unknown.touch()
                with self.assertRaisesRegex(ValueError, "Unexpected queue output"):
                    queue.prepare(True, {"plan": "original"})

    def test_refusal_never_starts_stage_c(self):
        import queue_runner as queue

        with TemporaryDirectory(dir=HERE) as directory:
            for codes, calls in (([0, 2], 2), ([0, 0, 0, 2], 4)):
                with (patch.object(sys, "argv", ["queue_runner.py"]),
                      patch.object(queue, "HERE", Path(directory)), patch.object(queue, "registration"),
                      patch.object(queue, "prepare"), patch.object(queue, "script", side_effect=codes) as run,
                      patch.object(queue, "stage_c") as walk_stage):
                    self.assertEqual(queue.main(), 2)
                    self.assertEqual(run.call_count, calls)
                    walk_stage.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
