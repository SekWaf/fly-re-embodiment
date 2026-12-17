"""Check leg-loop settings, plume transforms and scorer without a brain."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from run import ARMS, SEEDS, SPIKE_COLUMNS, pilot, trial_settings, trials
from steer_pilot_smoke import check_geometry, check_scores
from steer_pilot_score import LEG_CLASSES, load_leg_bindings, load_trial, movement


def check_short_results(root):
    def short_settings(arm, seed, bearing):
        return trial_settings(arm, seed, bearing) | {"max_duration_s": 0.2}

    seed, bearing = SEEDS[0], "left"
    baseline = root / "pre-change"
    scored_off = root / "scored-off"
    original = baseline.joinpath("trace.jsonl").read_bytes()
    current = scored_off.joinpath("trace.jsonl").read_bytes()
    rows = [json.loads(line) for line in current.splitlines()]
    assert len(rows) == len(original.splitlines()) == 10
    for row in rows:
        for key in pilot.LEG_TELEMETRY:
            del row[key]
    projected = "".join(json.dumps(row, allow_nan=False) + "\n" for row in rows).encode("utf-8")
    assert projected == original, "Scored legs-off legacy fields differ from the pre-change trace"

    manifests = [json.loads(folder.joinpath("manifest.json").read_text(encoding="utf-8"))
                 for folder in (baseline, scored_off)]
    assert manifests[0]["config"] == manifests[1]["config"]
    config = short_settings(ARMS[-1], seed, bearing)
    bindings = load_leg_bindings(config["dataset_path"])
    on = root / "option-smoke" / "on"
    trials_to_audit = {"scored_off": (scored_off, ARMS[-1]), "on": (on, ARMS[0])}
    checks = {}
    for label, (folder, arm) in trials_to_audit.items():
        trial = load_trial(folder, arm, seed, bearing, settings=short_settings,
                           leg_columns=SPIKE_COLUMNS, leg_bindings=bindings)
        assert all(not any(row[f"{name}_drive_mismatch"])
                   for row in trial["rows"] for name in LEG_CLASSES)
        checks[label] = {
            "drive_matches_replay": True,
            "expected_drive_hz_sum_left_right": {
                name: [sum(row[f"{name}_expected_drive_hz"][side] for row in trial["rows"])
                       for side in range(2)]
                for name in LEG_CLASSES
            },
            "walking": {name: value for name, value in movement(trial, walking=True)[0].items()
                        if "walking" in name or "speed" in name},
        }
    summary = {
        "seed": seed, "bearing": bearing, "seconds": 0.2, "rows": len(rows),
        "original_fields_byte_equal": True, "removed_fields": pilot.LEG_TELEMETRY,
        "baseline_trace_sha256": sha256(original).hexdigest(),
        "scored_off_trace_sha256": sha256(current).hexdigest(),
        "projected_trace_sha256": sha256(projected).hexdigest(),
        "source_sha256": [m["environment"]["source"]["tree_sha256"] for m in manifests],
        **checks,
    }
    root.joinpath("comparison.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--short-results", type=Path)
    args = parser.parse_args()
    pilot.setup_imports()
    if args.short_results is not None:
        check_short_results(args.short_results.resolve())
        return
    from fly_reembodiment.foraging import validate_food_config

    active, blind, legs_off = ARMS
    differences = {active: set(), blind: {"odor_blind"}, legs_off: {"leg_mechanosensation"}}
    assert len(set(trials())) == 48
    for arm, seed, bearing in trials():
        config = trial_settings(arm, seed, bearing)
        matched = trial_settings(active, seed, bearing)
        assert config["leg_mechanosensation"] == (arm != legs_off)
        assert config["odor_blind"] == (arm == blind)
        assert {key for key in config if config[key] != matched[key]} == differences[arm] | (
            set() if arm == active else {"benchmark_arm"}
        )
        validate_food_config(config)
    check_geometry(SEEDS)
    with TemporaryDirectory(prefix="leg-loop-fixtures-") as folder:
        check_scores(Path(folder), arms=ARMS, seeds=SEEDS, settings=trial_settings, leg_columns=SPIKE_COLUMNS)
    print("No-brain checks passed. Brain simulations started: 0.")


if __name__ == "__main__":
    main()
