#!/usr/bin/env python3
"""Judge the open-loop smell test (runs/al-measured/PLAN.md): graded relay and FB5AB responses,
an odor-stop signal, no runaway activity, and the controls.

    uv run --frozen python scripts/al_measured_summary.py runs/al-measured/main \
        --controls runs/al-measured/shuffled --legacy runs/al-measured/legacy
"""

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

LEVELS = (0.01, 0.03, 0.1, 0.3, 1.0)
# Pre-registered thresholds (PLAN.md)
REST_PN_MAX_HZ = 10.0
PN_RISE_MIN_HZ = 20.0
FB_RISE_MIN_HZ = 5.0
FB_REST_MAX_HZ = float("inf")
HALF = 0.5  # the lowest level may give at most this fraction of the top level's rise
OFF_MIN_HZ = 2.0
OFF_SEEDS_MIN_FRACTION = 0.75
BRAIN_MAX_HZ = 2.0
OFF_GROUPS = (
    "PN_vinegar_L",
    "PN_vinegar_R",
    "ALLN_excitatory",
    "ALLN_inhibitory",
    "FB5AB",
    "DNa02_L",
    "DNa02_R",
    "DNa01_L",
    "DNa01_R",
)


def load(folder: Path) -> dict:
    report = json.loads((folder / "report.json").read_text("utf-8"))
    bin_s = report["bin_s"]
    pre, on, off = report["pre_s"], report["on_s"], report["off_s"]
    out = {}
    for r in report["results"]:
        out.setdefault(r["trial"], {})[r["seed"]] = {
            g: np.asarray(v) for g, v in r["bins_hz"].items()
        }
    return {"trials": out, "bin_s": bin_s, "pre": pre, "on": on, "off": off}


def window(data, series, a_s, b_s):
    k = round(a_s / data["bin_s"]), round(b_s / data["bin_s"])
    return float(np.mean(series[k[0] : k[1]]))


def on_mean(data, series):  # 0.3 s after onset to the end of the odor
    return window(data, series, data["pre"] + 0.3, data["pre"] + data["on"])


def level_curve(data, group, groups=None):
    """Mean over seeds of the group's ON rate at each level (groups: list to average)."""
    names = groups or [group]
    curve = {}
    for c in (0.0, *LEVELS):
        runs = data["trials"].get(f"both_{c:g}", {})
        if runs:
            curve[c] = float(
                np.mean([np.mean([on_mean(data, s[g]) for g in names]) for s in runs.values()])
            )
    return curve


def graded(curve, rest_max, rise_min, strict_steps, step_min):
    """Graded = rises with concentration (no step down by more than 0.25 Hz), at least
    ``strict_steps`` of the four steps rise by ``step_min`` Hz, the lowest level gives at most
    half of the top level's rise (not all-or-none), the top level rises by ``rise_min`` over no
    odor, and the no-odor rate is at most ``rest_max``."""
    levels = [c for c in LEVELS if c in curve]
    values = [curve[c] for c in levels]
    steps = [b - a for a, b in itertools.pairwise(values)]
    rise = curve[1.0] - curve[0.0]
    checks = {
        "monotone": all(s >= -0.25 for s in steps),
        "strict_steps": sum(s >= step_min for s in steps) >= strict_steps,
        "not_all_or_none": curve[0.01] - curve[0.0] <= HALF * rise,
        "top_rise": rise >= rise_min,
        "rest_ok": curve[0.0] <= rest_max,
    }
    return {
        "curve": {str(k): round(v, 2) for k, v in curve.items()},
        "checks": checks,
        "pass": bool(all(checks.values())),
    }


def off_response(data, level):
    """Per group: seeds with a change of at least OFF_MIN_HZ in the 0.5 s after the odor stops,
    relative to the 0.5 s before the odor started, with the same sign in at least 75% of seeds."""
    runs = data["trials"].get(f"both_{level:g}", {})
    pre0, on_end = data["pre"] - 0.5, data["pre"] + data["on"]
    found = {}
    for g in OFF_GROUPS:
        deltas = []
        for s in runs.values():
            base = window(data, s[g], pre0, data["pre"])
            after = window(data, s[g], on_end, on_end + 0.5)
            deltas.append(after - base)
        deltas = np.asarray(deltas)
        n = len(deltas)
        up, down = int((deltas >= OFF_MIN_HZ).sum()), int((deltas <= -OFF_MIN_HZ).sum())
        found[g] = {
            "mean_change_hz": round(float(deltas.mean()), 2),
            "seeds_up": up,
            "seeds_down": down,
            "n": n,
            "signal": bool(max(up, down) >= OFF_SEEDS_MIN_FRACTION * n),
        }
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("main", type=Path)
    parser.add_argument("--controls", type=Path, help="scrambled-connectome run")
    parser.add_argument("--legacy", type=Path, help="cut lobe and x0.16 reference run")
    args = parser.parse_args()
    out = {}
    for label, folder in (
        ("main", args.main),
        ("scrambled", args.controls),
        ("legacy", args.legacy),
    ):
        if folder is None:
            continue
        d = load(folder)
        pn = level_curve(d, None, ["PN_vinegar_L", "PN_vinegar_R"])
        fb = level_curve(d, "FB5AB")
        brain_max = max(
            float(np.max(s["BRAIN"]))
            for runs in d["trials"].values()
            for s in runs.values()
            if "BRAIN" in s
        )
        res = {
            "pn": graded(pn, REST_PN_MAX_HZ, PN_RISE_MIN_HZ, 3, 1.0),
            "fb5ab_fall_hz": round(fb[0.0] - fb[1.0], 2),
            "fb5ab": graded(fb, FB_REST_MAX_HZ, FB_RISE_MIN_HZ, 2, 0.5),
            "off": {f"c={c:g}": off_response(d, c) for c in (0.3, 1.0)},
            "brain_max_bin_hz": round(brain_max, 2),
            "no_runaway": brain_max <= BRAIN_MAX_HZ,
        }
        nodor = d["trials"].get("both_0", {})
        res["no_odor_off_signal"] = {
            g: bool(
                max(
                    sum(
                        window(d, s[g], d["pre"] + d["on"], d["pre"] + d["on"] + 0.5)
                        - window(d, s[g], d["pre"] - 0.5, d["pre"])
                        >= OFF_MIN_HZ
                        for s in nodor.values()
                    ),
                    sum(
                        window(d, s[g], d["pre"] + d["on"], d["pre"] + d["on"] + 0.5)
                        - window(d, s[g], d["pre"] - 0.5, d["pre"])
                        <= -OFF_MIN_HZ
                        for s in nodor.values()
                    ),
                )
                >= OFF_SEEDS_MIN_FRACTION * max(1, len(nodor))
            )
            for g in OFF_GROUPS
        }
        res["off_pass"] = bool(
            any(
                v["signal"] and not res["no_odor_off_signal"][g]
                for c in res["off"].values()
                for g, v in c.items()
            )
        )
        out[label] = res
    main_res = out["main"]
    primary = (
        main_res["pn"]["pass"]
        and main_res["fb5ab"]["pass"]
        and main_res["off_pass"]
        and main_res["no_runaway"]
        and (
            "scrambled" not in out
            or not (out["scrambled"]["pn"]["pass"] or out["scrambled"]["fb5ab"]["pass"])
        )
    )
    out["primary_met"] = bool(primary)
    (args.main / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
