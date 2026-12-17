#!/usr/bin/env python3
"""Frozen input checks and predictions from docs/tracks/leg-senses-PLAN.md."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

DT, TRIAL_S = 0.02, 3.0
SHARDS = {1: tuple(range(169, 175)), 2: tuple(range(175, 181))}
ARMS = ("off", "stand", "straight", "left_only", "right_only", "straight_hook_claw_club",
        "straight_touch", "left_turn", "right_turn")
CLASSES = {
    "hook": ("SNpp39", "SNpp41"), "claw": ("SNpp50", "SNpp51"),
    "club": ("SNpp40", "SNpp47", "SNpp56", "SNpp57", "SNpp60"), "touch": ("SNta29",),
}
TARGETS = ("DNa02", "AN04B003", "AN03A008")
LEGS = ("lf", "lm", "lh", "rf", "rm", "rh")
TYPES = tuple(typ for types in CLASSES.values() for typ in types)
SEEDS = (*SHARDS[1], *SHARDS[2])
MIN_AGREEMENT = 9
WALKING_BENCHMARK_HZ = 20.0
CANNOT_SHOW = (
    "The source of real walking firing, closed-loop effects, active front-leg hook suppression, "
    "correctness of borrowed scales, contributions from undriven sensors, or interaction with odour or wind."
)
# Frozen reference to the thick mean traces in Mamiya et al. 2018 Fig. 5D.
# Both preference groups have separate branches after flexion and extension.
ANGLE_DEG = (15, 30, 45, 60, 72, 90, 108, 120, 135, 150, 162, 166, 170, 180)
POSITION = {
    ("SNpp50", -1): (.95, .79, .55, .34, .20, .05, .01, .02, .02, .05, .08, .08, .07, .10),
    ("SNpp50", 1): (.93, .75, .38, .17, .08, .03, .03, .04, .08, .12, .17, .19, .19, .19),
    ("SNpp51", -1): (.10, .10, .08, .05, .03, .03, .03, .07, .26, .59, .83, .88, .86, .84),
    ("SNpp51", 1): (.07, .07, .03, .02, .01, .02, .08, .20, .44, .75, .94, .95, .92, .86),
}
BRISTLE_BY_MS = np.repeat((280, 60, 40, 20, 40, 20, 20, 20, 20, 20, 0), 50)


def trace_paths():
    for folder in (Path("runs/leg-trace"), Path("runs/leg-senses/replay-input")):
        paths = {stem: folder / f"{stem}.npz" for stem in ("stand", "straight", "left", "right")}
        try:
            for path in paths.values():
                with path.open("rb"):
                    pass
        except PermissionError:
            if folder.name == "replay-input":
                raise
        else:
            return paths


def annotation_bindings(table):
    """Reference assignment from the pinned MaleCNS rows, independent of the encoder."""
    segment_nerves = {"f": ("ProLN", "ProAN", "VProN", "DProN"),
                     "m": ("MesoLN",), "h": ("MetaLN",)}
    sensory = table.loc[table.superclass.eq("vnc_sensory")]
    result = {}
    for leg in LEGS:
        cells = sensory.loc[sensory.rootSide.eq(leg[0].upper())
                            & sensory.entryNerve.isin(segment_nerves[leg[1]])]
        for typ in TYPES:
            if typ != "SNta29" or leg[1] == "f":
                result.update({cell: (leg, typ) for cell in cells.index[cells.type.eq(typ)]})
    return result


def reference_samples(path, *, stationary=False):
    with np.load(path) as trace:
        ms = float(trace["sample_interval_s"]) * 1000
        i = np.rint(np.arange(150) * 20 / ms).astype(int) if not stationary else np.zeros(150, int)
        j = [list(trace["leg_names"]).index(leg) for leg in LEGS]
        tarsal_columns = [i for i, name in enumerate(trace["segment_names"]) if name.startswith("tarsus")]
        angle = trace["feti_angle_rad"][np.ix_(i, j)] * (180 / np.pi)
        speed = trace["feti_rate_rad_s"][np.ix_(i, j)] * (180 / np.pi)
        contact = trace["contact"][np.ix_(i, j, tarsal_columns)].any(axis=2)
    return np.stack((angle, np.zeros_like(speed) if stationary else speed, contact))


def reference_rates(sample, typ):
    angle, speed, contact = sample
    if typ == "SNpp39":
        return 50 * (speed > 50)
    if typ == "SNpp41":
        return 50 * (speed < -50)
    if typ in CLASSES["club"]:
        return 21 * (np.abs(speed) > 50)
    if typ == "SNta29":
        contact = contact.astype(bool)
        onsets = np.flatnonzero(contact & ~np.r_[contact[0], contact[:-1]])
        ages = np.arange(1, 21) - 1
        rate = np.zeros(len(contact))
        for onset in onsets:
            end = next((t for t in range(onset + 1, len(contact)) if not contact[t]), len(contact))
            for t in range(onset, min(end, onset + 25)):
                rate[t] = BRISTLE_BY_MS[(t - onset) * 20 + ages].mean()
        return rate
    indices = np.maximum.accumulate(np.where(speed != 0, np.arange(len(speed)) + 1, 0))
    history = np.r_[0, np.sign(speed)][indices]
    flexion = np.interp(angle, ANGLE_DEG, POSITION[typ, -1])
    extension = np.interp(angle, ANGLE_DEG, POSITION[typ, 1])
    return 40 * np.where(history < 0, flexion, np.where(history > 0, extension, (flexion + extension) / 2))


def reference_replay(paths):
    source = {name: reference_samples(path, stationary=name == "stand") for name, path in paths.items()}
    unilateral = np.concatenate((source["straight"][:, :, :3], source["stand"][:, :, 3:]), axis=2)
    mirror = unilateral[:, :, [3, 4, 5, 0, 1, 2]]
    return {
        "stand": source["stand"], "straight": source["straight"],
        "left_only": unilateral, "right_only": mirror,
        "straight_hook_claw_club": source["straight"], "straight_touch": source["straight"],
        "left_turn": source["left"], "right_turn": source["right"],
    }


def check_encoder(path, bindings, samples):
    with np.load(path) as logged:
        ids = logged["ids"].tolist()
        rates = logged["rates_hz"]
        arms = logged["arms"].tolist()
        left, right = logged["left_only"], logged["right_only"]
    if arms != list(ARMS) or rates.shape != (len(ARMS), 150, len(ids)) or len(ids) != len(set(ids)):
        raise ValueError(f"{path}: invalid per-window input archive")
    index = {cell: i for i, cell in enumerate(ids)}
    expected = np.zeros_like(rates)
    missing = set()
    phases = {}
    for arm, sample in samples.items():
        a = arms.index(arm)
        cache = {(leg, typ): reference_rates(sample[:, :, i], typ)
                 for i, leg in enumerate(LEGS) for typ in TYPES}
        for cell, (leg, typ) in bindings.items():
            if ((arm == "straight_touch" and typ != "SNta29")
                    or (arm == "straight_hook_claw_club" and typ == "SNta29")):
                continue
            hz = cache[leg, typ]
            if cell in index:
                expected[a, :, index[cell]] = hz
            elif np.any(hz > 0):
                missing.add(arm)
        if arm == "left_only" or arm == "right_only":
            side = 0 if arm == "left_only" else 3
            speed = sample[1, :, side:side + 3]
            contact = sample[2, :, side].astype(int)
            phases[arm] = all((np.any(speed > 50), np.any(speed < -50),
                               np.all(sample[1, :, 3 - side:6 - side] == 0),
                               np.any(np.diff(contact) > 0), np.any(np.diff(contact) < 0)))
    differences = np.isclose(rates, expected, rtol=0, atol=1e-8).all(axis=(1, 2))
    return {
        "rates_by_arm": {arm: bool(matches and arm not in missing)
                         for arm, matches in zip(ARMS, differences, strict=True)},
        "excluded_ids_zero": not any(np.any(rates[:, :, index[cell]]) for cell in index.keys() - bindings.keys()),
        "exact_mirror": bool(np.array_equal(left[:, :, [3, 4, 5, 0, 1, 2]], right)
                             and np.allclose(left, samples["left_only"], rtol=0, atol=1e-8)
                             and np.allclose(right, samples["right_only"], rtol=0, atol=1e-8)),
        "phase_coverage": phases,
    }


def stats(values):
    values = np.asarray(values)
    n = len(values)
    sd = float(values.std(ddof=1))
    return {
        "n": n, "mean": float(values.mean()), "sd": sd, "se": sd / n**0.5,
        "positive": int((values > 0).sum()), "negative": int((values < 0).sum()),
    }


def capture_check(path):
    with np.load(path) as trace:
        n = round(TRIAL_S / float(trace["sample_interval_s"]))
        order = [list(trace["leg_names"]).index(leg) for leg in LEGS]
        if len(trace["time_s"]) < n:
            raise ValueError("straight trace must cover three seconds")
        angle = np.rad2deg(trace["feti_angle_rad"][:n, order]).mean(axis=0)
        duty = trace["contact"][:n, order].any(axis=2).mean(axis=0)
    angle_gap = np.abs(angle[:3] - angle[3:])
    duty_gap = np.abs(duty[:3] - duty[3:])
    return {
        "passed": bool(np.all(angle_gap <= 5) and np.all(duty_gap <= 0.10)),
        "legs": ("front", "middle", "hind"),
        "angle_gap_deg": angle_gap.tolist(), "duty_gap_fraction": duty_gap.tolist(),
    }


def read_trials(root):
    from fly_reembodiment.brain.malecns import annotations

    paths = trace_paths()
    hashes = {stem: hashlib.sha256(path.read_bytes()).hexdigest() for stem, path in paths.items()}
    manifest = Path("runs/hungry-pilot/active-24001/manifest.json").read_bytes()
    dataset = Path(json.loads(manifest)["config"]["dataset_path"])
    table = annotations(dataset)
    bindings = annotation_bindings(table)
    side_groups = {
        name: {
            side: tuple(cell for cell, (leg, typ) in bindings.items()
                        if typ in types and leg.startswith(side[0]))
            for side in ("left", "right")
        }
        for name, types in CLASSES.items()
    }
    for name in TARGETS:
        side_groups[name] = {
            side: tuple(table.index[table.type.eq(name) & table.side.eq(side)]) for side in ("left", "right")
        }
    samples = reference_replay(paths)
    checks = {f"w{worker}": check_encoder(root / f"w{worker}" / "input_rates.npz", bindings, samples)
              for worker in SHARDS}
    rows, repeats = [], {}
    reference = None
    for worker, seeds in SHARDS.items():
        path = root / f"w{worker}"
        data = json.loads((path / "trials.json").read_text(encoding="utf-8"))
        expected = {
            "worker": worker, "smoke": False, "duration_s": TRIAL_S, "window_s": DT,
            "odour": 0.0, "wind_hz": 0.0, "dn_drive_hz": 0.0, "trace_sha256": hashes,
            "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
        }
        if any(data.get(key) != value for key, value in expected.items()):
            raise ValueError(f"w{worker}: incompatible settings or replay traces")
        trial_rows = data["rows"][:-1]
        repeat = data["rows"][-1]
        keys = [(row["seed"], row["arm"]) for row in trial_rows]
        if sorted(keys) != sorted((seed, arm) for seed in seeds for arm in ARMS):
            raise ValueError(f"w{worker}: missing, duplicate or unexpected trials")
        repeat_of = keys.index((seeds[0], "straight"))
        with np.load(path / "all_counts.npz") as raw:
            counts, ids = raw["counts"], raw["neuron_ids"]
        if counts.shape != (len(data["rows"]), len(ids)):
            raise ValueError(f"w{worker}: all-cell counts do not align with trial rows")
        model = (data["manifest_sha256"], data["weights_sha256"])
        if reference is None:
            reference = (model, ids)
        elif reference[0] != model or not np.array_equal(reference[1], ids):
            raise ValueError("workers used different brain settings or neuron IDs")
        repeats[f"w{worker}"] = bool(
            data["repeat_of"] == repeat_of and data["replicate_identical"]
            and trial_rows[repeat_of] == repeat and np.array_equal(counts[repeat_of], counts[-1])
        )
        columns = {cell: i for i, cell in enumerate(ids.tolist())}
        group_columns = {name: {side: [columns[cell] for cell in group] for side, group in sides.items()}
                         for name, sides in side_groups.items()}
        for row, values in zip(trial_rows, counts[:-1], strict=True):
            grouped = {name: {side: int(values[index].sum()) for side, index in sides.items()}
                       for name, sides in group_columns.items()}
            if grouped != row["spikes"]:
                raise ValueError(f"w{worker}: spikes do not match the all-cell archive for {row['seed']} {row['arm']}")
            row["afferent_cells"] = {cell: int(values[columns[cell]]) for cell in bindings}
        rows.extend(trial_rows)
    return rows, repeats, capture_check(paths["straight"]), checks, bindings


def score(rows, repeats, mirror, encoder_checks, bindings=None):
    trials = {(row["seed"], row["arm"]): row for row in rows}
    if len(rows) != len(SEEDS) * len(ARMS) or set(trials) != {
        (seed, arm) for seed in SEEDS for arm in ARMS
    }:
        raise ValueError("scoring requires all twelve matched seeds and nine arms")

    counts = {
        arm: {
            name: np.asarray([[trials[seed, arm]["spikes"][name][side] for side in ("left", "right")]
                              for seed in SEEDS])
            for name in (*TARGETS, *CLASSES)
        }
        for arm in ARMS
    }
    recruitment = {
        arm: {name: stats(counts[arm][name][:, side] - counts["stand"][name][:, side]) for name in CLASSES}
        for arm, side in (("left_only", 0), ("right_only", 1))
    }
    def positive_beyond(result):
        return result["mean"] > result["sd"] and result["positive"] >= MIN_AGREEMENT

    checks = {
        "worker_1_repeat_identical": repeats["w1"],
        "worker_2_repeat_identical": repeats["w2"],
        "straight_capture_angle_and_duty_mirror": mirror["passed"],
        "excluded_ids_zero": all(check["excluded_ids_zero"] for check in encoder_checks.values()),
        "off_encoder_input_zero": all(check["rates_by_arm"]["off"] for check in encoder_checks.values()),
    }
    arm_input_agreement = {
        arm: all(check["rates_by_arm"][arm] for check in encoder_checks.values()) for arm in ARMS
    }
    mirror_checks = {
        "exact_stimulus_exchange": all(check["exact_mirror"] for check in encoder_checks.values()),
        "phase_coverage_both_sides": all(all(check["phase_coverage"].values())
                                         for check in encoder_checks.values()),
        **{f"{arm}_{name}_recruited": positive_beyond(result)
           for arm, classes in recruitment.items() for name, result in classes.items()},
    }

    dna = {arm: groups["DNa02"] / TRIAL_S for arm, groups in counts.items()}
    center = {arm: values.mean(axis=1) for arm, values in dna.items()}
    lr = {arm: values[:, 0] - values[:, 1] for arm, values in dna.items()}
    combined = center["straight"] - center["off"]
    p1 = stats(combined)
    p2 = stats(np.abs(lr["straight"]) - np.abs(lr["off"]))
    p3 = stats(lr["left_only"] - lr["right_only"])
    movement = stats(center["straight"] - center["stand"])
    orientation_lr = int(((lr["left_only"] > 0) & (lr["right_only"] < 0)).sum())
    orientation_rl = int(((lr["left_only"] < 0) & (lr["right_only"] > 0)).sum())

    if center["straight"].mean() < 5:
        verdict1 = "counts against: straight mean below 5 Hz"
    elif abs(p1["mean"]) <= p1["sd"]:
        verdict1 = "counts against: paired change within SD"
    elif positive_beyond(p1):
        verdict1 = "holds"
    elif p1["mean"] < 0:
        verdict1 = "counts against: paired change is negative beyond SD"
    else:
        verdict1 = "counts against: fewer than 9 of 12 differences are positive"
    if abs(p3["mean"]) <= p3["sd"]:
        verdict3 = "counts against: paired turn difference within SD"
    elif max(orientation_lr, orientation_rl) < MIN_AGREEMENT:
        verdict3 = "counts against: fewer than 9 of 12 output pairs swap with a consistent orientation"
    else:
        verdict3 = f"holds: {'positive' if p3['mean'] > 0 else 'negative'} paired turn difference"

    common = all(checks[key] for key in checks if key != "off_encoder_input_zero")
    readable12 = common and checks["off_encoder_input_zero"] and arm_input_agreement["straight"]
    readable3 = common and all(mirror_checks.values()) and all(
        arm_input_agreement[arm] for arm in ("stand", "left_only", "right_only")
    )
    movement_readable = readable12 and arm_input_agreement["stand"]
    verdicts = (verdict1 if readable12 else "not readable", "descriptive" if readable12 else "not readable",
                verdict3 if readable3 else "not readable")
    parts = {}
    for arm in ("straight_hook_claw_club", "straight_touch"):
        effect = stats(center[arm] - center["off"])
        readable_part = common and checks["off_encoder_input_zero"] and arm_input_agreement[arm]
        parts[arm] = {
            "readable": readable_part,
            "paired_increment_hz": effect,
            "share_of_full_increment": effect["mean"] / p1["mean"]
            if readable_part and readable12 and p1["mean"] else None,
        }
    arm_stats = {}
    for arm in ARMS:
        arm_stats[arm] = {
            "DNa02_mean_hz": stats(center[arm]),
            "DNa02_left_minus_right_hz": stats(lr[arm]),
            "decoder_yaw_deg_s_positive_left": stats([trials[seed, arm]["yaw_deg_s"] for seed in SEEDS]),
            "by_side": {
                side: {
                    **{f"{name}_hz": stats(counts[arm][name][:, i] / TRIAL_S) for name in TARGETS},
                    **{f"{name}_spikes": stats(counts[arm][name][:, i]) for name in CLASSES},
                }
                for i, side in enumerate(("left", "right"))
            },
        }
    afferents = {}
    if bindings is not None:
        for arm in ARMS:
            per_cell = {cell: [trials[seed, arm]["afferent_cells"][cell] for seed in SEEDS]
                        for cell in bindings}
            afferents[arm] = {}
            for leg, typ in sorted(set(bindings.values())):
                cells = {cell: stats(per_cell[cell]) for cell, group in bindings.items() if group == (leg, typ)}
                side = "left" if leg.startswith("l") else "right"
                afferents[arm].setdefault(typ, {}).setdefault(side, {}).update(cells)
    return {
        "seeds": SEEDS, "input_checks": checks, "mirror_input_checks": mirror_checks,
        "capture_mirror": mirror, "independent_encoder_checks": encoder_checks,
        "arm_input_agreement": arm_input_agreement,
        "unilateral_recruitment_spikes_vs_stand": recruitment,
        "predictions": dict(zip(("P1", "P2", "P3"), verdicts, strict=True)),
        "paired_differences_hz": {"P1": p1, "P2": p2, "P3": p3, "straight_minus_stand": movement},
        "P1_movement_attribution": (verdict1 == "holds" and positive_beyond(movement))
        if movement_readable else "not readable",
        "P3_opposite_sign_pairs": {"left_positive": orientation_lr, "right_positive": orientation_rl},
        "real_fly_walking_benchmark_hz": WALKING_BENCHMARK_HZ,
        "parts": parts, "arms": arm_stats, "afferent_cells_by_subtype_and_side": afferents,
        "cannot_show": CANNOT_SHOW,
    }


def dry_run():
    def rows_for(dna, *, bad_recruitment=False):
        rows = []
        for i, seed in enumerate(SEEDS):
            for arm in ARMS:
                aff = {"off": (0, 0), "left_only": (15, 8), "right_only": (8, 15)}.get(arm, (8, 8))
                if bad_recruitment and arm == "left_only":
                    aff = (8, 8)
                rates = dna.get(arm, (6, 6))
                left, right = rates(i) if callable(rates) else rates
                pairs = dict.fromkeys(TARGETS, (0, 0)) | dict.fromkeys(CLASSES, aff)
                pairs["DNa02"] = (left * 3, right * 3)
                rows.append({
                    "seed": seed, "arm": arm, "yaw_deg_s": 0,
                    "spikes": {name: {"left": l, "right": r} for name, (l, r) in pairs.items()},
                })
        return rows

    baseline = {"off": (2, 2), "stand": (3, 3), "left_only": (7, 5), "right_only": (5, 7)}
    cases = {
        "passes_with_movement": (baseline, ("holds", "descriptive", "holds: positive"), True),
        "passes_without_movement": (baseline | {"stand": (6, 6)},
                                    ("holds", "descriptive", "holds: positive"), False),
        "low_rate_and_negative_turn": (
            baseline | {"straight": (7, 1), "left_only": (5, 7), "right_only": (7, 5)},
            ("counts against: straight mean", "descriptive", "holds: negative"), False,
        ),
        "within_sd": ({}, ("counts against: paired change within SD", "descriptive",
                           "counts against: paired turn difference within SD"), False),
        "negative_p1": (baseline | {"off": (8, 8)},
                        ("counts against: paired change is negative", "descriptive", "holds: positive"), False),
        "under_9": (
            {"straight": lambda i: (8, 8) if i < 8 else (6, 6),
             "left_only": lambda i: (8, 6) if i < 8 else (6, 6)},
            ("counts against: fewer than 9", "descriptive", "counts against: fewer than 9"), False,
        ),
        "bad_input": (baseline, ("holds", "descriptive", "not readable"), True),
        "bad_repeat": (baseline, ("not readable",) * 3, "not readable"),
    }
    ideal_check = {
        "rates_by_arm": dict.fromkeys(ARMS, True), "excluded_ids_zero": True,
        "exact_mirror": True, "phase_coverage": {"left_only": True, "right_only": True},
    }
    for name, (dna, expected, movement) in cases.items():
        result = score(rows_for(dna, bad_recruitment=name == "bad_input"),
                       {"w1": True, "w2": name != "bad_repeat"}, {"passed": True},
                       {"w1": ideal_check, "w2": ideal_check})
        verdicts = result["predictions"]
        movement_actual = result["P1_movement_attribution"]
        if (not all(actual.startswith(prefix) for actual, prefix in zip(verdicts.values(), expected, strict=True))
                or movement_actual != movement):
            raise AssertionError(f"{name}: {verdicts}")
        print(f"{name} {json.dumps(verdicts | {'movement': movement_actual})}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs/leg-senses"))
    parser.add_argument("--dry-run", action="store_true", help="exercise verdicts with synthetic counts")
    args = parser.parse_args()
    if args.dry_run:
        dry_run()
        return
    result = score(*read_trials(args.root))
    (args.root / "score.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    failed = [name for name, passed in (result["input_checks"] | result["mirror_input_checks"]).items() if not passed]
    failed.extend(f"{arm} per-cell Hz" for arm, passed in result["arm_input_agreement"].items() if not passed)
    print(json.dumps({"failed_input_checks": failed, "predictions": result["predictions"]}, indent=2))


if __name__ == "__main__":
    main()
