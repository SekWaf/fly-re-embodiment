"""Apply the extra mirror PLAN to the held-still assay's saved counts and yaw."""

import argparse
import json
from pathlib import Path

import numpy as np
from mirror_extra_run import ARMS, ELIGIBLE, LEVELS, MANIFEST, SEEDS, SOURCE_IDS

SIDES = ("left", "right")
CONDITIONS = ("off", "on")


def summary(values):
    return {"n": len(values), "mean": float(np.mean(values)), "sd": float(np.std(values, ddof=1))}


def load(folder, condition):
    assay = json.loads((folder / "trials.json").read_text(encoding="utf-8"))
    diagnostic = json.loads((folder / "diagnostic.json").read_text(encoding="utf-8"))
    yaw = diagnostic["yaw_request_deg_s"]
    rows = assay["rows"]
    keys = [(row["level"], row["seed"], row["arm"]) for row in rows]
    expected = {(level, seed, arm) for level in LEVELS for seed in SEEDS for arm in ARMS}
    if len(keys) != len(expected) or set(keys) != expected or len(yaw) != len(rows):
        raise ValueError(f"{folder}: incomplete or duplicate trial grid")
    if (diagnostic["condition"] != condition or assay["duration_s"] != 2.0 or
            assay["manifest"].replace("\\", "/") != MANIFEST.as_posix()):
        raise ValueError(f"{folder}: unexpected condition, duration or manifest")
    mirrors = {entry["type"]: str(entry["new"]) for entry in diagnostic["added"]}
    expected_mirrors = set(ELIGIBLE) if condition == "on" else set()
    if set(mirrors) != expected_mirrors or len(mirrors) != len(diagnostic["added"]):
        raise ValueError(f"{folder}: invalid mirror provenance")
    for entry in diagnostic["added"]:
        if str(entry["from"]) != SOURCE_IDS[entry["type"]]:
            raise ValueError(f"{folder}: invalid source body in mirror provenance")
    with np.load(folder / "all_counts.npz", allow_pickle=False) as arrays:
        counts, ids = arrays["counts"], arrays["neuron_ids"]
    if counts.shape != (len(rows), len(ids)) or len(set(ids)) != len(ids) or (counts < 0).any():
        raise ValueError(f"{folder}: invalid spike archive")
    by_id = {cell: i for i, cell in enumerate(ids)}
    readouts = {}
    for i, (key, row) in enumerate(zip(keys, rows)):
        observables = {"yaw_request_deg_s": yaw[i]}
        for side in SIDES:
            for name in ("receptor", "DNa02", "turn"):
                observables[f"{name}_{side}"] = row[f"{name}_{side}"]
            observables[f"DNa01_{side}"] = row[f"turn_{side}"] - row[f"DNa02_{side}"]
        for name, cell in SOURCE_IDS.items():
            observables[name + "_source"] = int(counts[i, by_id[cell]])
            if name in mirrors:
                observables[name + "_mirror"] = int(counts[i, by_id[mirrors[name]]])
        if not np.isfinite(list(observables.values())).all():
            raise ValueError(f"{folder}: nonfinite readout")
        readouts[key] = observables
    replicated = assay["replicate_identical"] is True and diagnostic["replicate_yaw_identical"] is True
    return readouts, replicated, mirrors


def score_level(data, level, replicated):
    samples = {
        condition: {
            arm: {
                metric: np.array([data[condition][level, seed, arm][metric] for seed in SEEDS])
                for metric in data[condition][level, SEEDS[0], arm]
            }
            for arm in ARMS
        }
        for condition in CONDITIONS
    }

    receptor_checks = {}
    for arm in ARMS:
        for side in SIDES:
            name = f"receptor_{side}"
            off = samples["off"][arm][name].mean()
            on = samples["on"][arm][name].mean()
            receptor_checks[f"{arm}_{side}_within_2pct"] = bool(abs(on - off) <= 0.02 * off)
    for condition, arm_data in samples.items():
        for arm in ARMS[1:]:
            evoked = {
                side: float((arm_data[arm][f"receptor_{side}"] -
                             arm_data["none"][f"receptor_{side}"]).mean())
                for side in SIDES
            }
            if arm == "both":
                receptor_checks[f"{condition}_both_arrival"] = min(evoked.values()) > 0
            else:
                other = SIDES[1 - SIDES.index(arm)]
                receptor_checks[f"{condition}_{arm}_arrival"] = evoked[arm] > max(0, evoked[other])

    result = {
        "input_pass": all(receptor_checks.values()),
        "replicate_pass": replicated,
        "receptor_checks": receptor_checks,
    }
    if not result["input_pass"] or not replicated:
        result["receptor_readouts"] = {
            condition: {arm: {k: summary(v) for k, v in values.items() if k.startswith("receptor_")}
                        for arm, values in arm_data.items()}
            for condition, arm_data in samples.items()
        }
        return {**result, "verdict": "invalid"}

    lean, discrepancy, directional, totals = {}, {}, {}, {}
    for condition, arm_data in samples.items():
        evoked = {
            arm: {side: arm_data[arm][f"DNa02_{side}"] - arm_data["none"][f"DNa02_{side}"]
                  for side in SIDES}
            for arm in ARMS[1:]
        }
        lean[condition] = summary(evoked["both"]["left"] - evoked["both"]["right"])
        ipsi = evoked["left"]["left"] - evoked["right"]["right"]
        contra = evoked["left"]["right"] - evoked["right"]["left"]
        discrepancy[condition] = {
            "mean_profile_discrepancy": float(abs(ipsi.mean()) + abs(contra.mean())),
            "paired_seed_discrepancy": summary(abs(ipsi) + abs(contra)),
        }
        directional[condition] = {
            arm: summary(evoked[arm][arm] - evoked[arm][SIDES[1 - SIDES.index(arm)]])
            for arm in ("left", "right")
        }
        totals[condition] = {
            arm: summary(arm_data[arm]["turn_left"] + arm_data[arm]["turn_right"])
            for arm in ARMS[1:]
        }
    lean_gain = abs(lean["off"]["mean"]) - abs(lean["on"]["mean"])
    welch_se = float(np.sqrt(sum(stat["sd"] ** 2 / stat["n"] for stat in lean.values())))
    lean_threshold = max(2 * welch_se, *(stat["sd"] for stat in lean.values()))
    symmetry_gain = (discrepancy["off"]["mean_profile_discrepancy"] -
                     discrepancy["on"]["mean_profile_discrepancy"])
    symmetry_threshold = max(stat["paired_seed_discrepancy"]["sd"] for stat in discrepancy.values())
    checks = {
        "lean": lean_gain > lean_threshold,
        "symmetry": symmetry_gain > symmetry_threshold,
        "swaps_sides": all(stat["mean"] > stat["sd"] for stat in directional["on"].values()),
        "no_collapse": all(
            totals["off"][arm]["mean"] > 0 and
            totals["on"][arm]["mean"] >= 0.5 * totals["off"][arm]["mean"]
            for arm in ARMS[1:]
        ),
    }
    result.update({
        "verdict": "pass" if all(checks.values()) else "fail",
        "checks": checks,
        "lean": lean,
        "lean_gain": lean_gain,
        "welch_se": welch_se,
        "lean_threshold": lean_threshold,
        "discrepancy": discrepancy,
        "symmetry_gain": symmetry_gain,
        "symmetry_threshold": symmetry_threshold,
        "ipsi_minus_contra": directional,
        "turn_totals": totals,
        "readouts": {
            condition: {arm: {name: summary(values) for name, values in metrics.items()}
                        for arm, metrics in arm_data.items()}
            for condition, arm_data in samples.items()
        },
    })
    return result


def score(root):
    loaded = {condition: load(root / condition, condition) for condition in CONDITIONS}
    data = {condition: value[0] for condition, value in loaded.items()}
    replicated = all(value[1] for value in loaded.values())
    levels = {str(level): score_level(data, level, replicated) for level in LEVELS}
    verdicts = {result["verdict"] for result in levels.values()}
    verdict = "invalid" if "invalid" in verdicts else ("pass" if verdicts == {"pass"} else "fail")
    return {"verdict": verdict, "mirrors": loaded["on"][2], "levels": levels}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = score(args.root)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Mechanical verdict: {result['verdict']}. Requires independent review.")
    return {"pass": 0, "fail": 1, "invalid": 2}[result["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
