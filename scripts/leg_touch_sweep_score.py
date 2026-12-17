#!/usr/bin/env python3
"""Frozen scoring rules for docs/tracks/leg-touch-sweep-PLAN.md."""

import argparse
import json
from pathlib import Path

import numpy as np

from leg_senses_score import (
    DT, LEGS, MIN_AGREEMENT, SEEDS, SHARDS, TRIAL_S, annotation_bindings,
    reference_rates, reference_samples, stats, trace_paths,
)
from wind_still_run import MANIFEST

SCALES = (0.0, 0.1, 0.25, 0.5, 1.0)
ENDPOINTS = {0.0: "straight_hook_claw_club", 1.0: "straight"}
SIDES = ("left", "right")
MIN_WALK_HZ = 6.1
MEDIAN_WALK_HZ = 19.9
CANNOT_SHOW = (
    "Real touch strength, correctness of bristle location, closed-loop behaviour, "
    "effects of other leg sensor scales, or generalization beyond one leg trace."
)


def read_worker(folder):
    data = json.loads((folder / "trials.json").read_text(encoding="utf-8"))
    with np.load(folder / "all_counts.npz") as raw:
        counts, ids = raw["counts"], raw["neuron_ids"]
    if counts.shape != (len(data["rows"]), len(ids)):
        raise ValueError(f"{folder}: all-cell counts do not align with trial rows")
    return data, counts, ids


def endpoint_matches(rows, counts, reference_rows, reference_counts):
    historical = {(row["seed"], row["arm"]): (row, values)
                  for row, values in zip(reference_rows, reference_counts, strict=True)}
    matches = {}
    for row, values in zip(rows, counts, strict=True):
        k = row["k"]
        if k not in ENDPOINTS:
            continue
        arm = ENDPOINTS[k]
        old, old_values = historical[row["seed"], arm]
        renamed = {key: value for key, value in row.items() if key != "k"} | {"arm": arm}
        matches.setdefault(str(k), {})[str(row["seed"])] = (
            renamed == old and np.array_equal(values, old_values)
        )
    return matches


def frozen_rates():
    from fly_reembodiment.brain.malecns import annotations

    config = json.loads(MANIFEST.read_bytes())["config"]
    bindings = annotation_bindings(annotations(Path(config["dataset_path"])))
    samples = reference_samples(trace_paths()["straight"])
    by_group = {(leg, typ): reference_rates(samples[:, :, LEGS.index(leg)], typ)
                for leg, typ in set(bindings.values())}
    return {cell: by_group[group] for cell, group in bindings.items()}, {
        cell for cell, (_, typ) in bindings.items() if typ == "SNta29"
    }


def encoder_checks(ids, scales, rates, reference, touch_ids):
    steps = round(TRIAL_S / DT)
    if (tuple(scales) != SCALES or rates.shape != (len(SCALES), steps, len(ids))
            or len(set(ids)) != len(ids)):
        raise ValueError("invalid per-window input archive")
    columns = {cell: i for i, cell in enumerate(ids)}
    expected = np.zeros((steps, len(ids)))
    missing_active = set()
    for cell, hz in reference.items():
        if cell in columns:
            expected[:, columns[cell]] = hz
        elif np.any(hz > 0):
            missing_active.add(cell)
    is_touch = np.asarray([cell in touch_ids for cell in ids], dtype=bool)
    return {
        "encoder_all_active_cells_present": not missing_active,
        "encoder_zero_touch_at_k0": bool(np.all(rates[0, :, is_touch] == 0)),
        "encoder_each_window_matches_frozen_rates": all(
            np.allclose(actual, expected * np.where(is_touch, k, 1), rtol=0, atol=1e-8)
            for k, actual in zip(SCALES, rates, strict=True)
        ),
        "encoder_non_touch_rates_unchanged": bool(np.all(
            rates[:, :, ~is_touch] == rates[-1][:, ~is_touch]
        )),
    }


def read_trials(root, reference):
    rows, worker_checks, endpoints = [], {}, {}
    reference_rates_hz, touch_ids = frozen_rates()
    for worker, seeds in SHARDS.items():
        name = f"w{worker}"
        with np.load(root / name / "input_rates.npz") as archive:
            input_checks = encoder_checks(
                archive["ids"], archive["scales"], archive["rates_hz"], reference_rates_hz, touch_ids
            )
        worker_checks.update({f"{name}_{key}": passed for key, passed in input_checks.items()})
        data, counts, ids = read_worker(root / name)
        baseline, old_counts, old_ids = read_worker(reference / name)
        fixed = {"worker": worker, "smoke": False, "duration_s": TRIAL_S, "window_s": DT,
                 "odour": 0.0, "wind_hz": 0.0, "dn_drive_hz": 0.0}
        provenance = ("manifest_sha256", "weights_sha256")
        expected_rows = {(seed, k) for seed in seeds for k in SCALES}
        worker_rows = data["rows"][:-1]
        keys = [(row["seed"], row["k"]) for row in worker_rows]
        if len(keys) != len(expected_rows) or set(keys) != expected_rows:
            raise ValueError(f"{name}: missing, duplicate or unexpected trials")
        repeat_of = keys.index((seeds[0], 1.0))
        worker_checks.update({
            f"{name}_settings_match_baseline": (
                all(data.get(key) == baseline.get(key) == value for key, value in fixed.items())
                and all(data[key] == baseline[key] for key in provenance)
                and data["trace_sha256"]["straight"] == baseline["trace_sha256"]["straight"]
                and np.array_equal(ids, old_ids)
            ),
            f"{name}_repeat_identical": (
                data["repeat_of"] == repeat_of and data["replicate_identical"] is True
                and data["rows"][repeat_of] == data["rows"][-1]
                and np.array_equal(counts[repeat_of], counts[-1])
            ),
        })
        matches = endpoint_matches(worker_rows, counts[:-1], baseline["rows"][:-1], old_counts[:-1])
        for k, by_seed in matches.items():
            endpoints.setdefault(k, {}).update(by_seed)
        rows.extend(worker_rows)
    return rows, worker_checks, endpoints


def spearman(values):
    """Average tied ranks, with an undefined correlation for constant output."""
    values = np.asarray(values)
    ranks = (values > values[:, None]).sum(axis=0) + (values == values[:, None]).sum(axis=0) / 2
    if np.all(ranks == ranks[0]):
        return None
    return float(np.corrcoef(np.arange(len(values)), ranks)[0, 1])


def score(rows, worker_checks, endpoints):
    trials = {(row["seed"], row["k"]): row for row in rows}
    expected = {(seed, k) for seed in SEEDS for k in SCALES}
    if len(rows) != len(expected) or set(trials) != expected:
        raise ValueError("scoring requires all twelve matched seeds and five touch levels")

    def counts(group):
        return np.asarray([
            [[trials[seed, k]["spikes"][group][side] for side in SIDES] for k in SCALES]
            for seed in SEEDS
        ])

    dna = counts("DNa02")
    center = dna.sum(axis=2) / (2 * TRIAL_S)
    lean = (dna[:, :, 0] - dna[:, :, 1]) / TRIAL_S
    touch = counts("touch")
    an = counts("AN03A008") / TRIAL_S
    arm_stats = {
        str(k): {
            "DNa02_mean_hz": stats(center[:, i]),
            "DNa02_left_minus_right_hz": stats(lean[:, i]),
            "SNta29_spikes": {side: stats(touch[:, i, j]) for j, side in enumerate(SIDES)},
            "AN03A008_hz": {side: stats(an[:, i, j]) for j, side in enumerate(SIDES)},
            "yaw_deg_s": stats([trials[seed, k]["yaw_deg_s"] for seed in SEEDS]),
        }
        for i, k in enumerate(SCALES)
    }

    steps = np.diff(touch, axis=1)
    recruitment = {}
    for i, (low, high) in enumerate(zip(SCALES[:-1], SCALES[1:], strict=True)):
        positive = steps[:, i, :] > 0
        recruitment[f"{low}->{high}"] = {
            "paired_spikes_by_side": {side: stats(steps[:, i, j]) for j, side in enumerate(SIDES)},
            "both_sides_increased_seeds": [
                seed for seed, increased in zip(SEEDS, positive.all(axis=1), strict=True) if increased
            ],
        }

    means = {k: arm_stats[str(k)]["DNa02_mean_hz"]["mean"] for k in SCALES}
    checks = {
        **worker_checks,
        "SNta29_spikes_zero_at_k0": bool(np.all(touch[:, 0] == 0)),
        "SNta29_spikes_increase_at_every_step": all(
            len(step["both_sides_increased_seeds"]) >= MIN_AGREEMENT for step in recruitment.values()
        ),
        **{f"k{k}_exact_per_seed_reproduction": (
            set(endpoints[str(k)]) == {str(seed) for seed in SEEDS}
            and all(endpoints[str(k)].values())
        ) for k in ENDPOINTS},
    }
    correlations = {str(seed): spearman(values) for seed, values in zip(SEEDS, center, strict=True)}
    contrasts = {f"{SCALES[i]}->{SCALES[i + 1]}": stats(center[:, i + 1] - center[:, i])
                 for i in (1, 2)}
    p1_passes = all(delta["mean"] > delta["sd"] and delta["positive"] >= MIN_AGREEMENT
                    for delta in contrasts.values())
    dose_checks = {}
    for i, k in enumerate(SCALES[1:], start=1):
        delta = stats(center[:, i] - center[:, 0])
        reaches_floor = int((center[:, i] >= MIN_WALK_HZ).sum())
        dose_checks[k] = {
            "paired_increase_vs_k0_hz": delta,
            "seeds_at_or_above_6_1_hz": reaches_floor,
            "qualifies": reaches_floor >= MIN_AGREEMENT and delta["mean"] > delta["sd"],
        }
    qualified = [k for k, result in dose_checks.items() if result["qualifies"]]
    nonmonotonic = bool(qualified and any(k > qualified[0] and k not in qualified for k in dose_checks))
    p2_passes = all(dose_checks[k]["qualifies"] for k in (0.25, 0.5, 1.0))

    readable = all(checks.values())
    return {
        "seeds": SEEDS,
        "input_checks": checks,
        "endpoint_matches_by_seed": endpoints,
        "SNta29_recruitment": recruitment,
        "predictions": {
            "P1": ("passes" if p1_passes else "fails") if readable else "not readable",
            "P2": ("robust to fourfold attenuation on this trace" if p2_passes
                   else "robustness criterion not met") if readable else "not readable",
        },
        "P1_adjacent_reduced_dose_contrasts_hz": contrasts,
        "descriptive_spearman_by_seed": correlations,
        "P2_by_dose": dose_checks,
        "P2_qualifying_doses": qualified if readable else None,
        "P2_smallest_qualifying_dose": min(qualified, default=None) if readable else None,
        "P2_nonmonotonic_crossings": nonmonotonic if readable else None,
        "k_closest_to_19_9_hz": min(SCALES, key=lambda k: abs(means[k] - MEDIAN_WALK_HZ)),
        "arms": arm_stats,
        "cannot_show": CANNOT_SHOW,
    }


def dry_run():
    def rows_for(profile, *, weak_step=False, zero_leak=False):
        rows = []
        for i, seed in enumerate(SEEDS):
            rates = profile(i)
            for j, (k, hz) in enumerate(zip(SCALES, rates, strict=True)):
                left = j * 30
                right = (j - 1) * 30 if weak_step and j == 2 and i >= 8 else left
                if j == 0 and i == 0 and zero_leak:
                    left = 1
                rows.append({
                    "seed": seed, "k": k, "yaw_deg_s": 0.0,
                    "spikes": {"DNa02": dict.fromkeys(SIDES, hz * 3),
                               "AN03A008": dict.fromkeys(SIDES, 0),
                               "touch": {"left": left, "right": right}},
                })
        return rows

    repeat = {"w1_repeat_identical": True, "w2_repeat_identical": True}
    endpoints = {str(k): {str(seed): True for seed in SEEDS} for k in ENDPOINTS}

    def robust(_):
        return (0, 3, 7, 10, 20)

    holds = "robust to fourfold attenuation on this trace"
    fails = "robustness criterion not met"
    unreadable = ("not readable",) * 2
    cases = [
        ("robust", rows_for(robust), repeat, endpoints, ("passes", holds), [0.25, 0.5, 1.0], False),
        ("flat_reduced_doses", rows_for(lambda i: (0, 8, 8, 8, 20)), repeat, endpoints,
         ("fails", holds), [0.1, 0.25, 0.5, 1.0], False),
        ("only_eight_positive", rows_for(lambda i: robust(i) if i < 8 else (0, 7, 7, 10, 20)),
         repeat, endpoints, ("fails", holds), [0.25, 0.5, 1.0], False),
        ("exactly_nine_positive", rows_for(lambda i: robust(i) if i < 9 else (0, 7, 7, 10, 20)),
         repeat, endpoints, ("passes", holds), [0.25, 0.5, 1.0], False),
        ("within_paired_sd", rows_for(lambda i: (0, 6, 7 if i else 50, 60, 65)),
         repeat, endpoints, ("fails", fails), [0.5, 1.0], False),
        ("late_crossing", rows_for(lambda i: (0, 1, 2, 7, 20)), repeat, endpoints,
         ("passes", fails), [0.5, 1.0], False),
        ("nonmonotonic_crossing", rows_for(lambda i: (0, 3, 7, 4, 20)), repeat, endpoints,
         ("fails", fails), [0.25, 1.0], True),
        ("only_eight_reach_floor", rows_for(lambda i: (0, 1, 10 if i < 8 else 5, 15, 20)),
         repeat, endpoints, ("passes", fails), [0.5, 1.0], False),
        ("exactly_nine_reach_floor", rows_for(lambda i: (0, 1, 10 if i < 9 else 5, 15, 20)),
         repeat, endpoints, ("passes", holds), [0.25, 0.5, 1.0], False),
        ("floor_without_increase", rows_for(lambda i: (9, 6, 8, 12, 20)), repeat, endpoints,
         ("passes", fails), [0.5, 1.0], False),
        ("no_qualified_dose", rows_for(lambda i: (0, 1, 2, 3, 4)), repeat, endpoints,
         ("passes", fails), [], False),
        ("bad_recruitment", rows_for(robust, weak_step=True), repeat, endpoints,
         unreadable, None, None),
        ("nonzero_spikes_at_k0", rows_for(robust, zero_leak=True), repeat, endpoints,
         unreadable, None, None),
        ("bad_repeat", rows_for(robust), repeat | {"w2_repeat_identical": False}, endpoints,
         unreadable, None, None),
    ]
    for k, arm in ENDPOINTS.items():
        row = next(row for row in rows_for(robust) if row["k"] == k)
        baseline = {key: value for key, value in row.items() if key != "k"} | {"arm": arm}
        for label, old_row, old_counts in (
            ("exact", baseline, [0, 1]),
            ("row", baseline | {"yaw_deg_s": 0.5}, [0, 1]),
            ("counts", baseline, [0, 2]),
        ):
            outcome = endpoint_matches([row], [[0, 1]], [old_row], [old_counts])
            updated = {str(k): endpoints[str(k)] | outcome[str(k)]}
            expected = ("passes", holds) if label == "exact" else unreadable
            doses = [0.25, 0.5, 1.0] if label == "exact" else None
            cases.append((f"endpoint_k{k}_{label}", rows_for(robust), repeat,
                          endpoints | updated, expected, doses, False if doses else None))

    steps = round(TRIAL_S / DT)
    reference = {"touch": np.full(steps, 20.0), "hook": np.full(steps, 50.0)}
    rates = np.asarray([[[20 * k, 50]] * steps for k in SCALES])
    ids = ["touch", "hook"]
    for name, index, value, fails_check in (
        ("encoder_exact", (1, 7, 0), 2.0, None),
        ("encoder_wrong_touch_rate", (1, 7, 0), 2.1, "encoder_each_window_matches_frozen_rates"),
        ("encoder_nonzero_k0", (0, 7, 0), 0.1, "encoder_zero_touch_at_k0"),
        ("encoder_changed_hook_rate", (1, 7, 1), 50.1, "encoder_non_touch_rates_unchanged"),
    ):
        sample = rates.copy()
        sample[index] = value
        checks = encoder_checks(ids, SCALES, sample, reference, {"touch"})
        if fails_check and checks[fails_check]:
            raise AssertionError(f"{name}: {checks}")
        expected = unreadable if fails_check else ("passes", holds)
        doses = None if fails_check else [0.25, 0.5, 1.0]
        cases.append((name, rows_for(robust), repeat | checks, endpoints, expected, doses,
                      False if doses else None))

    if spearman([1, 1, 1, 1, 1]) is not None or not np.isclose(
        spearman([1, 2, 2, 3, 4]), np.sqrt(0.95)
    ):
        raise AssertionError("unexpected Spearman handling of tied ranks")

    for name, rows, checks, matches, expected, qualified, nonmonotonic in cases:
        result = score(rows, checks, matches)
        actual = tuple(result["predictions"].values())
        if (actual != expected or result["P2_qualifying_doses"] != qualified
                or result["P2_smallest_qualifying_dose"] != min(qualified or [], default=None)
                or result["P2_nonmonotonic_crossings"] != nonmonotonic):
            raise AssertionError(f"{name}: {actual}, qualifying={result['P2_qualifying_doses']}")
        print(f"{name}: {actual}, qualifying={qualified}, nonmonotonic={nonmonotonic}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs/leg-touch-sweep"))
    parser.add_argument("--reference", type=Path, default=Path("runs/leg-senses"))
    parser.add_argument("--dry-run", action="store_true", help="exercise all verdicts with synthetic trials")
    args = parser.parse_args()
    if args.dry_run:
        dry_run()
        return 0
    result = score(*read_trials(args.root, args.reference))
    (args.root / "score.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    failed = [name for name, passed in result["input_checks"].items() if not passed]
    print(json.dumps({"failed_input_checks": failed, "predictions": result["predictions"]}, indent=2))
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
