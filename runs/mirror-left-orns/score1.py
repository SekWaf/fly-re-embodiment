"""Score the 36 registered held-still trials."""

from pathlib import Path

from stage1 import DISCARD, DURATION, MIRRORS, ODORS, OUTPUT, SEEDS, trial_path
from support import RESULTS, SIDES, load_json, stats, write_json


def counts(path: Path, mirror, odor, seed):
    trial = load_json(path)
    expected = {
        "kind": "stage_1", "mirror": mirror, "odor_arm": odor, "seed": seed,
        "odor": list(ODORS[odor]), "simulated_s": DURATION, "discard_s": DISCARD,
    }
    if any(trial[key] != value for key, value in expected.items()):
        raise ValueError(f"Incorrect Stage 1 metadata in {path}")
    result = trial["spikes"]
    for group in ("ORN", "PN", "DNa02"):
        for side in SIDES:
            if type(result[group][side]) is not int or result[group][side] < 0:
                raise ValueError(f"Incorrect Stage 1 spike count in {path}")
    return result


def difference(row, group):
    return row[group]["left"] - row[group]["right"]


def score(output):
    rows = {
        mirror: {odor: [counts(trial_path(output, mirror, odor, seed), mirror, odor, seed)
                        for seed in SEEDS] for odor in ODORS}
        for mirror in MIRRORS
    }
    input_checks, groups = {}, {}
    for mirror, arms in rows.items():
        for odor in ("left", "right"):
            for side in SIDES:
                excess = stats(
                    stimulus["ORN"][side] - baseline["ORN"][side]
                    for stimulus, baseline in zip(arms[odor], arms["none"], strict=True)
                )
                rise = excess["mean"] > excess["sd"]
                input_checks[f"{mirror}-{odor}-{side}"] = excess | {"pass": rise == (side == odor)}
        summaries = {
            odor: {group: {side: stats(row[group][side] for row in trials) for side in SIDES}
                   for group in ("ORN", "PN", "DNa02")}
            for odor, trials in arms.items()
        }
        dna02 = {
            odor: stats(difference(row, "DNa02") for row in arms[odor])
            for odor in ("left", "right")
        }
        groups[mirror] = {"spikes": summaries, "DNa02_L_minus_R": dna02,
                          "DNa02_left_only_minus_right_only": stats(
                              left - right for left, right in zip(
                                  dna02["left"]["values"], dna02["right"]["values"], strict=True
                              )
                          )}
    report = {
        "seeds": SEEDS, "input_checks": input_checks, "arms": groups,
        "limits": "Development seeds and fixed odors. This assay does not establish walking "
                  "steering, generalization, or the identity of missing left cells.",
    }
    if not all(check["pass"] for check in input_checks.values()):
        return report | {"verdict": "FAIL", "reason": "Stage 1 input check failed"}

    absolute_a = {}
    for mirror, arms in rows.items():
        i_left, i_right, asymmetry = [], [], []
        for left, right, baseline in zip(arms["left"], arms["right"], arms["none"], strict=True):
            zero = difference(baseline, "PN")
            il = difference(left, "PN") - zero
            ir = zero - difference(right, "PN")
            i_left.append(il)
            i_right.append(ir)
            asymmetry.append((ir - il) / (ir + il) if ir + il else None)
        groups[mirror].update(I_left=stats(i_left), I_right=stats(i_right), A={
            **stats(a for a in asymmetry if a is not None), "by_seed": asymmetry,
        })
        absolute_a[mirror] = [abs(a) for a in asymmetry if a is not None]
        groups[mirror]["abs_A"] = stats(absolute_a[mirror])
    if any(len(values) != len(SEEDS) for values in absolute_a.values()):
        return report | {"verdict": "FAIL", "reason": "A is undefined for at least one matched seed"}
    reduction = stats(
        off - on for off, on in zip(absolute_a["off"], absolute_a["on"], strict=True)
    )
    passes = groups["on"]["abs_A"]["mean"] <= 0.2 and reduction["mean"] > reduction["sd"]
    return report | {"verdict": "PASS" if passes else "FAIL", "paired_abs_A_reduction": reduction}


def main():
    try:
        result = score(OUTPUT)
    except (OSError, KeyError, TypeError, ValueError) as error:
        result = {"verdict": "FAIL", "reason": str(error)}
    write_json(RESULTS / "score1.json", result)
    print(f"Stage 1 {result['verdict']}", flush=True)
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
