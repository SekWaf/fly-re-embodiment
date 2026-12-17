"""Run with python -m unittest discover -s runs/rrn-smell-trace/fixtures."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run import (
    COMMAND,
    ODOR,
    RECEPTORS,
    RRN,
    SEEDS,
    SIDES,
    save_trial,
    sha256,
    trial_path,
    write_json,
)
from score import ARM_SETTINGS, stage2_arms
from score import main as score_cli


class SyntheticTrials:
    def __init__(self, results):
        self.results = results
        self.groups = {
            kind: {side: [cell] for side, cell in pair.items()}
            for kind, pair in (COMMAND | {"RRN": RRN}).items()
        }
        for number, kind in enumerate(
            (
                "DNa02",
                "DNp09",
                "CL208",
                "CL209",
                "SMP459",
                "SMP460",
                "SMP461",
                "SMP467",
                "SMP468",
                *RECEPTORS,
            ),
            start=1,
        ):
            self.groups[kind] = {"left": [str(2 * number)], "right": [str(2 * number + 1)]}
        self.groups["ORN_DM1_VA2"] = {
            side: [cell for group in RECEPTORS for cell in self.groups[group][side]]
            for side in SIDES
        }
        self.groups["ORN"] = {side: ids.copy() for side, ids in self.groups["ORN_DM1_VA2"].items()}
        self.rosters = {
            "Brake-A": {"left": ["81"], "right": ["82"], "unknown": []},
            "Brake_B": {"left": ["83"], "right": [], "unknown": []},
            "Brake_C": {"left": ["84"], "right": [], "unknown": []},
            "Brake_D": {"left": ["85"], "right": [], "unknown": []},
            "none": {side: [] for side in (*SIDES, "unknown")},
        }
        cells = {
            cell for groups in self.groups.values() for group in groups.values() for cell in group
        } | {"80", "81", "82", "83", "84", "85"}
        self.cells = sorted(cells, key=int)
        self.positions = {cell: i for i, cell in enumerate(self.cells)}
        order_path = results / "cells.json"
        write_json(order_path, {"cell_ids": self.cells, "groups": self.groups})
        self.order_hash = sha256(order_path)
        anatomy = {
            "relays": [{"id": "80", "type": "Relay"}],
            "simulated_cells_by_candidate_type_and_side": self.rosters,
            "inhibitory_cells": [
                {"id": cell, "type": kind, "transmitter": "gaba", "total_target_synapses": weight}
                for cell, kind, weight in (
                    ("81", "Brake-A", 24),
                    ("82", "Brake-A", 8),
                    ("83", "Brake_B", 32),
                    ("84", "Brake_C", 16),
                    ("85", "Brake_D", 16),
                )
            ],
        }
        write_json(results / "anatomy.json", anatomy)

    def trial(self, stage, kind, hz, smell, seed, scenario):
        counts_by_id = dict.fromkeys(self.cells, 0)
        seed_position = seed - SEEDS[stage][0]
        command_count = {(0, "none"): 2, (0, "both"): 10, (6, "none"): 14, (6, "both"): 10}[
            hz, smell
        ]
        if (hz, smell) == (6, "both"):
            if scenario in {"no-replication", "baseline-fail"}:
                command_count = 22
            elif stage == 2 and kind == "Brake-A" and scenario == "pass":
                command_count = 16
        if stage == 2 and kind == "Brake_B" and scenario == "pass":
            command_count = {(0, "none"): 50, (0, "both"): 50, (6, "none"): 54, (6, "both"): 56}[
                hz, smell
            ]
        if scenario == "unchanged-D":
            command_count = 2 if (hz, smell) == (0, "none") else 14
            if kind != "none" and (hz, smell) == (0, "both"):
                command_count = 6
        for group in (*COMMAND, "DNa02"):
            for ids in self.groups[group].values():
                counts_by_id[ids[0]] = command_count
        if scenario == "unchanged-D" and kind != "none" and (hz, smell) == (0, "both"):
            counts_by_id[COMMAND["DNg100"]["left"]] += 4
            counts_by_id[COMMAND["DNg100"]["right"]] -= 4
        for side in SIDES:
            counts_by_id[RRN[side]] = 12 if hz else 0
            counts_by_id[self.groups["ORN_DM1"][side][0]] = 9 if smell == "both" else 5
            counts_by_id[self.groups["ORN_VA2"][side][0]] = 8 if smell == "both" else 5
        if scenario == "rrn-failed" and hz == 6 and smell == "none":
            counts_by_id[RRN["left"]] = 3
        if scenario == "odor-failed" and hz == 6 and seed_position < 3:
            for group in RECEPTORS:
                counts_by_id[self.groups[group]["right"][0]] = 5
        if (
            scenario == "odor-noisy"
            and (stage == 1 or kind == "Brake-A")
            and (hz, smell, seed_position) == (6, "both", 0)
        ):
            counts_by_id[self.groups["ORN_DM1"]["right"][0]] += 200
        if stage == 2 and kind == "Brake-A" and hz == 6:
            if smell == "none":
                counts_by_id[RRN["left"]] -= 1
            else:
                counts_by_id[RRN["right"]] += 2
                counts_by_id[self.groups["ORN_VA2"]["left"][0]] += 3
        counts_by_id["80"] = 4 if (hz, smell) == (6, "none") else 0
        if stage == 1 and (hz, smell) == (6, "both") and scenario != "no-candidates":
            counts_by_id.update({"81": 2, "82": 2, "83": 2, "84": 2, "85": 2})
            counts_by_id["84"] = 2 if seed_position < 13 else 0
            counts_by_id["85"] = 2 if seed_position < 12 else 0
        roster = self.rosters[kind]
        silenced = sorted(cell for ids in roster.values() for cell in ids)
        if scenario == "silencing-failed" and silenced:
            counts_by_id[silenced[0]] = 1
        grouped = {
            group: {side: sum(counts_by_id[cell] for cell in ids) for side, ids in sides.items()}
            for group, sides in self.groups.items()
        }
        row = {
            "stage": stage,
            "silence_type": kind,
            "hz": hz,
            "smell": smell,
            "seed": seed,
            "duration_s": 2.0,
            "decoder_span_hz": 25.0,
            "odor_level": 0.17 if smell == "both" else 0.0,
            "cells": {k: v for k, v in self.groups.items() if k not in ODOR},
            "odor_input_spikes": {name: grouped.pop(name) for name in ODOR},
            "spike_counts": grouped,
            "forward_drive_mean": 0.1,
            "forward_drive_final": 0.2,
            "silenced_ids": silenced,
            "silenced_ids_by_side": roster,
            "mirrored_missing": bool(silenced) and not bool(roster["right"]),
            "cell_order_sha256": self.order_hash,
        }
        if scenario == "input-missing":
            del row["odor_input_spikes"]["ORN_DM1_VA2"]
        if scenario == "trial-missing" and seed_position == 0 and (hz, smell) == (6, "both"):
            return
        vector = np.array([counts_by_id[cell] for cell in self.cells], dtype=np.int32)
        save_trial(trial_path(self.results, stage, kind, hz, smell, seed), row, vector)

    def write_stage(self, stage, scenario="pass", arms=("none",)):
        for kind in arms:
            for hz, smell in ARM_SETTINGS:
                for seed in SEEDS[stage]:
                    current = scenario
                    if scenario == "baseline-fail" and kind != "none":
                        current = "pass"
                    self.trial(stage, kind, hz, smell, seed, current)


class ScoresTest(unittest.TestCase):
    def new_fixture(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        return SyntheticTrials(Path(temporary.name))

    def run_scorer(self, fixture, stage, status):
        results = fixture.results
        command = f"stage{stage}"
        self.assertEqual(
            score_cli([command, "--results", str(results)]), 2 if status == "INVALID" else 0
        )
        report = json.loads((results / command / "score.json").read_text())
        self.assertEqual(report["status"], status, report.get("errors"))
        return report

    def test_stage1_pass_effects_candidate_ranking_and_m2(self):
        fixture = self.new_fixture()
        fixture.write_stage(1)
        report = self.run_scorer(fixture, 1, "PASS")
        self.assertEqual(report["replication"]["negative"], 16)
        self.assertEqual(report["replication"]["mean"], -6)
        self.assertEqual([row["id"] for row in report["M2_relays"]], ["80"])
        self.assertEqual(stage2_arms(fixture.results), ("none", "Brake-A", "Brake_B", "Brake_C"))
        candidates = report["candidate_types_ranked"]
        self.assertEqual([row["score"] for row in candidates[:2]], [32, 32])
        self.assertEqual(candidates[2]["qualifying_cells"][0]["D"]["positive"], 13)
        with np.load(fixture.results / "stage1" / "per-cell-effects.npz") as data:
            i = fixture.positions[COMMAND["DNg97"]["left"]]
            self.assertEqual([data[f"{effect}_mean_hz"][i] for effect in "RSDI"], [6, 4, -2, -6])
            self.assertEqual([data[f"{effect}_sample_sd_hz"][i] for effect in "RSDI"], [0, 0, 0, 0])

    def test_stage1_fail_and_empty_candidate_list_skip_stage2(self):
        for scenario, status in (("no-replication", "FAIL"), ("no-candidates", "PASS")):
            with self.subTest(scenario=scenario):
                fixture = self.new_fixture()
                fixture.write_stage(1, scenario)
                self.run_scorer(fixture, 1, status)
                self.assertEqual(stage2_arms(fixture.results), ())
                self.run_scorer(fixture, 2, "SKIPPED")
                if scenario == "no-candidates":
                    handoff = json.loads(
                        (fixture.results / "stage1" / "candidates.json").read_text()
                    )
                    self.assertEqual(handoff["candidates"], [])
                    self.assertEqual([row["id"] for row in handoff["M2_relays"]], ["80"])

    def test_stage1_invalid_inputs_and_missing_trial(self):
        for scenario in ("input-missing", "rrn-failed", "odor-failed", "trial-missing"):
            with self.subTest(scenario=scenario):
                fixture = self.new_fixture()
                fixture.write_stage(1, scenario)
                report = self.run_scorer(fixture, 1, "INVALID")
                self.assertNotIn("replication", report)
                if scenario == "odor-failed":
                    inputs = report["input_check"]["arms"]["none"]
                    gate = inputs["DM1_VA2_both_minus_none_spikes"]["6"]["right"]
                    self.assertEqual(gate["positive"], 13)
                    self.assertGreater(gate["mean"], gate["sample_sd"])
                    self.assertFalse(gate["pass"])

    def test_stage2_pass_boundary_broad_warning_and_one_sided_type(self):
        fixture = self.new_fixture()
        fixture.write_stage(1)
        self.run_scorer(fixture, 1, "PASS")
        fixture.write_stage(2, arms=stage2_arms(fixture.results))
        report = self.run_scorer(fixture, 2, "PASS")
        a, b, c = (report["candidates"][kind] for kind in ("Brake-A", "Brake_B", "Brake_C"))
        self.assertEqual(a["Delta_hz"]["mean"], a["half_baseline_hz"])
        self.assertEqual(report["numeric_passes_without_registered_warnings"], ["Brake-A"])
        self.assertEqual(b["status"], "PASS")
        self.assertEqual(len(b["warnings"]), 2)
        self.assertTrue(b["interaction_mean_sign_reversal"])
        self.assertEqual(c["status"], "FAIL")
        self.assertTrue(report["input_check"]["arms"]["Brake_B"]["silencing"]["mirrored_missing"])

    def test_odor_gate_rejects_high_spread_despite_passing_sign_count(self):
        for stage in (1, 2):
            with self.subTest(stage=stage):
                fixture = self.new_fixture()
                arms = ("none",)
                if stage == 2:
                    fixture.write_stage(1)
                    self.run_scorer(fixture, 1, "PASS")
                    arms = stage2_arms(fixture.results)
                fixture.write_stage(stage, "odor-noisy", arms)
                report = self.run_scorer(fixture, stage, "INVALID")
                by_arm = report["input_check"]["arms"]
                inputs = by_arm["none" if stage == 1 else "Brake-A"]
                if stage == 2:
                    self.assertTrue(
                        by_arm["none"]["DM1_VA2_both_minus_none_spikes"]["6"]["right"]["pass"]
                    )
                gate = inputs["DM1_VA2_both_minus_none_spikes"]["6"]["right"]
                self.assertEqual(gate["positive"], len(SEEDS[stage]))
                self.assertLess(gate["mean"], gate["sample_sd"])
                self.assertFalse(gate["pass"])
                split = inputs["receptor_both_minus_none_spikes"]["6"]
                self.assertEqual(split["left"]["ORN_DM1"]["mean"], 4)
                self.assertEqual(split["right"]["ORN_VA2"]["mean"], 3)
                self.assertGreater(split["right"]["ORN_DM1"]["sample_sd"], 0)
                self.assertNotIn("replication", report)
                self.assertNotIn("candidates", report)

    def test_stage2_numeric_pass_with_unchanged_D(self):
        fixture = self.new_fixture()
        write_json(
            fixture.results / "stage1" / "candidates.json",
            {"status": "PASS", "replicated": True, "candidates": [{"type": "Brake-A"}]},
        )
        fixture.write_stage(2, "unchanged-D", stage2_arms(fixture.results))
        report = self.run_scorer(fixture, 2, "PASS")
        candidate = report["candidates"]["Brake-A"]
        self.assertEqual(report["baseline_S_hz"]["mean"], 6)
        self.assertEqual(report["baseline_D_hz"]["mean"], 0)
        self.assertEqual(candidate["smell_at_RRN_off_hz"]["mean"], 2)
        self.assertEqual(candidate["smell_at_RRN_rest_hz"]["mean"], 0)
        self.assertEqual(candidate["S_change_hz"]["mean"], -4)
        self.assertEqual(candidate["D_change_hz"]["mean"], 0)
        self.assertEqual(candidate["Delta_hz"]["mean"], 4)
        self.assertEqual(candidate["half_baseline_hz"], 3)
        self.assertFalse(candidate["interaction_mean_sign_reversal"])
        self.assertEqual(report["numeric_passes_without_registered_warnings"], ["Brake-A"])
        self.assertNotIn("specific_interaction_carriers", report)
        self.assertNotIn("specific_interaction_carrier", candidate)
        cells = candidate["command_cell_interactions_hz"]
        self.assertEqual(
            set(cells), {cell for sides in COMMAND.values() for cell in sides.values()}
        )
        for side, silenced_I, delta in (("left", -4, 2), ("right", 0, 6)):
            cell = cells[COMMAND["DNg100"][side]]
            for name, mean in (("I_none", -6), ("I_k", silenced_I), ("Delta_k", delta)):
                self.assertEqual(cell[name]["mean"], mean)
                self.assertEqual(cell[name]["sample_sd"], 0)
                self.assertEqual(cell[name]["n"], 12)
        inputs = report["input_check"]["arms"]["Brake-A"]
        self.assertEqual(inputs["spike_counts_by_condition"]["6hz-none"]["RRN"]["left"]["mean"], 11)
        self.assertEqual(
            inputs["spike_counts_by_condition"]["6hz-both"]["RRN"]["right"]["mean"], 14
        )
        changes = inputs["silencing"]["spike_count_changes_vs_none"]
        self.assertEqual(changes["6hz-none"]["RRN"]["left"]["mean"], -1)
        self.assertEqual(changes["6hz-both"]["RRN"]["right"]["mean"], 2)
        self.assertEqual(changes["6hz-both"]["ORN_VA2"]["left"]["mean"], 3)

    def test_stage2_fail_and_invalid_cases(self):
        for scenario in (
            "fail",
            "input-missing",
            "odor-failed",
            "rrn-failed",
            "trial-missing",
            "silencing-failed",
            "baseline-fail",
        ):
            with self.subTest(scenario=scenario):
                fixture = self.new_fixture()
                # Stage 1 handoff selection is covered end to end by the other cases.
                write_json(
                    fixture.results / "stage1" / "candidates.json",
                    {
                        "status": "PASS",
                        "replicated": True,
                        "candidates": [{"type": "Brake-A"}],
                    },
                )
                fixture.write_stage(2, scenario, stage2_arms(fixture.results))
                report = self.run_scorer(fixture, 2, "FAIL" if scenario == "fail" else "INVALID")
                if scenario == "fail":
                    self.assertEqual(
                        report["verdict"],
                        "none of the screened types met the intervention criterion.",
                    )
                else:
                    self.assertNotIn("candidates", report)


if __name__ == "__main__":
    unittest.main()
