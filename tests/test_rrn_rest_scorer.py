"""Dry-run the frozen Roadrunner scorer with synthetic 64-trial folders."""

import json
import runpy
from pathlib import Path

import pytest

SCORER = runpy.run_path(str(Path(__file__).resolve().parents[1] / "runs/rrn-rest/score.py"))


@pytest.fixture
def trials(tmp_path):
    directory = tmp_path / "trials"
    directory.mkdir()
    sizes = SCORER["GROUP_SIZES"]
    ids = iter(map(str, range(1, 101)))
    cells = {
        kind: {side: [next(ids) for _ in range(n)] for side in SCORER["SIDES"]}
        for kind, n in sizes.items()
    }
    for hz in SCORER["DOSES"]:
        for smell in SCORER["SMELLS"]:
            for seed in SCORER["SEEDS"]:
                count = hz + (2 if smell == "both" else 0)
                counts = {kind: {"left": count, "right": count} for kind in sizes}
                counts["RRN"] = {"left": hz * 2, "right": hz * 2}
                odor_count = 12 if smell == "both" else 10
                row = {
                    "seed": seed,
                    "hz": hz,
                    "smell": smell,
                    "duration_s": 2.0,
                    "odor_level": 0.17 if smell == "both" else 0.0,
                    "decoder_span_hz": 25,
                    "cells": cells,
                    "spike_counts": counts,
                    "odor_input_spikes": {
                        "ORN": {"left": 2 * odor_count, "right": 2 * odor_count},
                        "ORN_DM1_VA2": {"left": odor_count, "right": odor_count},
                    },
                    "forward_drive_mean": 0.1,
                }
                (directory / f"{hz}hz-{smell}-{seed}.json").write_text(
                    json.dumps(row), encoding="utf-8"
                )
    return directory


def score_trials(directory, status):
    output = directory.parent / "score.json"
    expected_exit = 2 if status == "INVALID" else 0
    assert SCORER["main"](["--trials", str(directory), "--output", str(output)]) == expected_exit
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["status"] == status
    if status == "INVALID":
        assert "P1" not in report and "P2" not in report
    return report


def test_pass(trials):
    report = score_trials(trials, "PASS")
    assert report["seeds"] == list(range(61042001, 61042009))
    assert report["P1"]["positive"] == report["P2"]["positive"] == 8
    assert report["dose_descriptive"]["none"]["monotonic"]
    assert not any(report["counts_against"].values())


def test_failed_outputs(trials):
    for path in trials.glob("6hz-*.json"):
        row = json.loads(path.read_text(encoding="utf-8"))
        for group in SCORER["WALK"]:
            row["spike_counts"][group] = {"left": 0, "right": 0}
        path.write_text(json.dumps(row), encoding="utf-8")
    report = score_trials(trials, "FAIL")
    assert all(report["counts_against"].values())
    assert not report["dose_descriptive"]["none"]["monotonic"]


def test_missing_rrn_count(trials):
    path = trials / "6hz-none-61042001.json"
    row = json.loads(path.read_text(encoding="utf-8"))
    del row["spike_counts"]["RRN"]["left"]
    path.write_text(json.dumps(row), encoding="utf-8")
    assert "RRN must have both" in score_trials(trials, "INVALID")["errors"][0]


def test_missing_trial(trials):
    (trials / "6hz-none-61042001.json").unlink()
    assert score_trials(trials, "INVALID")["n_trials"] == 63


@pytest.mark.parametrize(
    ("dose", "side", "total", "status"),
    [
        (6, "left", 74, "INVALID"),
        (6, "left", 75, "PASS"),
        (6, "right", 119, "PASS"),
        (6, "right", 120, "INVALID"),
        (0, "right", 7, "PASS"),
        (0, "right", 8, "INVALID"),
    ],
)
def test_rrn_baseline_total_boundaries(trials, dose, side, total, status):
    seeds = SCORER["SEEDS"]
    base, extra = divmod(total, len(seeds))
    for i, seed in enumerate(seeds):
        path = trials / f"{dose}hz-none-{seed}.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        row["spike_counts"]["RRN"][side] = base + (i < extra)
        path.write_text(json.dumps(row), encoding="utf-8")
    report = score_trials(trials, status)
    assert report["input_check"]["RRN_total_spikes_by_no_smell_arm_side"][f"{dose}hz-none"][side] == total
    if status == "INVALID":
        assert report["errors"] == ["RRN baseline input check failed"]


@pytest.mark.parametrize(
    ("group", "value"),
    [("ORN", None), ("ORN_DM1_VA2", None), ("ORN", -1), ("ORN_DM1_VA2", 1.0), ("ORN", True)],
)
def test_missing_or_invalid_odor_count(trials, group, value):
    path = trials / "10hz-none-61042008.json"
    row = json.loads(path.read_text(encoding="utf-8"))
    counts = row["odor_input_spikes"][group]
    if value is None:
        del counts["left"]
    else:
        counts["left"] = value
    path.write_text(json.dumps(row), encoding="utf-8")
    assert group in score_trials(trials, "INVALID")["errors"][0]


@pytest.mark.parametrize(
    ("differences", "positive", "above_sd", "status"),
    [
        ([2] * 7 + [0], 7, True, "PASS"),
        ([2] * 6 + [0, 0], 6, True, "INVALID"),
        ([1] * 7 + [100], 8, False, "INVALID"),
    ],
)
def test_odor_contrast_by_dose_and_side(trials, differences, positive, above_sd, status):
    for seed, difference in zip(SCORER["SEEDS"], differences, strict=True):
        path = trials / f"2hz-both-{seed}.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        row["odor_input_spikes"]["ORN_DM1_VA2"]["right"] = 10 + difference
        path.write_text(json.dumps(row), encoding="utf-8")
    report = score_trials(trials, status)
    contrasts = report["input_check"]["DM1_VA2_both_minus_none_spikes_by_dose_side"]
    assert set(contrasts) == {"0hz", "2hz", "6hz", "10hz"}
    assert all(set(sides) == {"left", "right"} for sides in contrasts.values())
    stats = contrasts["2hz"]["right"]
    assert stats["n"] == 8 and stats["positive"] == positive
    assert (stats["mean"] > stats["sample_sd"]) == above_sd
    assert stats["pass"] == (status == "PASS")
    if status == "INVALID":
        assert report["errors"] == ["DM1/VA2 odor input check failed"]


def test_pass_rule_needs_seven_positive_pairs_and_mean_strictly_above_sample_sd():
    paired = SCORER["paired"]
    baseline = [0] * 8
    assert paired([2] * 7 + [0], baseline)["pass"]
    assert not paired([2] * 6 + [0, 0], baseline)["pass"]
    outlier = paired([0.1] * 7 + [10], baseline)
    assert outlier["positive"] == 8 and not outlier["pass"]
