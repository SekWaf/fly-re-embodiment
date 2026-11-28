#!/usr/bin/env python3
"""Summarise the weaker-odor side test (runs/olf-dose/PLAN.md): at which odor rates, if
any, does the smelled side reach the steering neurons DNa01/DNa02?

Reads ``report.json`` files written by ``olfactory_steering_test.py`` (one per rate,
conditions "left antenna" and "right antenna"). Per trial, the steering difference is
(DNa01 + DNa02 left) minus (DNa01 + DNa02 right) spikes, as the closed-loop decoder uses.
Per rate, it compares left-antenna and right-antenna trials with a two-sided
Mann-Whitney U test.

    uv run --frozen python scripts/olfactory_dose_summary.py runs/olf-dose/rate-*/report.json \\
        --output runs/olf-dose/summary.json --plot docs/results/2026-11-24-odor-dose.png \\
        --reference runs/olf-bal/report.json
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import mannwhitneyu

SIDE_COLOR = {"left antenna": "#2a78d6", "right antenna": "#eb6834"}  # categorical 1, 2
RELAY = ("DM1_lPN", "VA2_adPN")


def steering_difference(named: dict, types=("DNa01", "DNa02")) -> int:
    return sum(named[f"{t} left"] - named[f"{t} right"] for t in types)


def summarise(report: dict, alpha: float) -> dict:
    by_condition: dict = {}
    for trial in report["trials"]:
        by_condition.setdefault(trial["condition"], []).append(trial)
    out = {"rate_hz": report["rate_hz"], "conditions": {}}
    for condition, trials in by_condition.items():
        named = [t["named_spikes"] for t in trials]
        out["conditions"][condition] = {
            "seeds": [t["seed"] for t in trials],
            "steering_difference": [steering_difference(n) for n in named],
            "dna02_difference": [steering_difference(n, ("DNa02",)) for n in named],
            "steering_left_mean": float(
                np.mean([n["DNa01 left"] + n["DNa02 left"] for n in named])
            ),
            "steering_right_mean": float(
                np.mean([n["DNa01 right"] + n["DNa02 right"] for n in named])
            ),
            "relay_mean": {
                f"{r} {s}": float(np.mean([n[f"{r} {s}"] for n in named]))
                for r in RELAY
                for s in ("left", "right")
            },
        }
    left = out["conditions"].get("left antenna")
    right = out["conditions"].get("right antenna")
    if left and right:
        for key in ("steering_difference", "dna02_difference"):
            a, b = left[key], right[key]
            if a == b or len(set(a + b)) == 1:
                p = 1.0  # identical samples: no evidence of a difference
            else:
                p = float(mannwhitneyu(a, b, alternative="two-sided").pvalue)
            out[f"{key}_test"] = {
                "median_left_antenna": float(np.median(a)),
                "median_right_antenna": float(np.median(b)),
                "p_two_sided": p,
            }
        t = out["steering_difference_test"]
        out["side_signal"] = bool(
            t["p_two_sided"] < alpha and t["median_left_antenna"] > t["median_right_antenna"]
        )
    return out


def plot(summaries: list[dict], references: list[dict], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    rng = np.random.default_rng(0)
    groups = [(summaries, True), (references, False)]
    for k, (condition, color) in enumerate(SIDE_COLOR.items()):
        for group, filled in groups:
            for s in group:
                d = np.array(s["conditions"][condition]["steering_difference"])
                x = s["rate_hz"] * (1.08 if k else 0.93) * np.exp(rng.uniform(-0.03, 0.03, len(d)))
                first = s is group[0]
                suffix = "" if filled else " (earlier run, 3 seeds)"
                ax1.scatter(
                    x,
                    d,
                    s=30,
                    lw=0.8 if filled else 1.2,
                    facecolor=color if filled else "white",
                    edgecolor="white" if filled else color,
                    zorder=3,
                    label=f"odor on {condition}{suffix}" if first else None,
                )
            if not group:
                continue
            for side, marker, line in (("left", "o", "-"), ("right", "s", "--")):
                hz = [
                    2
                    * np.mean(
                        [s["conditions"][condition]["relay_mean"][f"{r} {side}"] for r in RELAY]
                    )
                    for s in group
                ]
                ax2.plot(
                    [s["rate_hz"] for s in group],
                    hz,
                    marker + (line if filled else ""),
                    color=color,
                    mfc=color if filled else "white",
                    label=f"odor on {condition}: {side} relay" if filled else None,
                )
    for group, _ in groups:
        for s in group:
            p = s.get("steering_difference_test", {}).get("p_two_sided")
            if p is not None:
                ax1.annotate(
                    f"p = {p:.2f}",
                    (s["rate_hz"], 1.02),
                    xycoords=("data", "axes fraction"),
                    ha="center",
                    fontsize=9,
                )
    rates = [s["rate_hz"] for s in summaries + references]
    for ax in (ax1, ax2):
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks(rates)
        ax.set_xticklabels([f"{r:g}" for r in rates])
        ax.set_xlabel("odor input rate per receptor neuron (Hz)")
        ax.grid(alpha=0.2)
    ax1.axhline(0, color="#999", lw=0.8, ls="--")
    ax1.set_ylabel("steering spikes, left minus right (0.5 s)")
    ax1.set_title("Does the smelled side reach the steering neurons?", pad=18)
    ax1.legend(fontsize=8, frameon=False, loc="lower right")
    ax2.set_ylim(0, 300)
    ax2.set_ylabel("relay neuron firing rate (Hz), mean of DM1 and VA2 PNs")
    ax2.set_title("Relay neurons: no odor = 0 Hz, weakest odor already near top", pad=18)
    ax2.legend(fontsize=8, frameon=False, loc="lower right")
    fig.suptitle(
        "Balanced + 40% brain, whole brain, no body, odor on one antenna only "
        "(filled: 6 seeds, pre-set test; open: earlier 150 Hz run)",
        fontsize=11,
    )
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--alpha", type=float, default=0.05 / 4, help="per-rate threshold")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plot", type=Path)
    parser.add_argument(
        "--reference", type=Path, nargs="*", default=[], help="plotted only, not tested"
    )
    args = parser.parse_args()
    summaries = sorted(
        (summarise(json.loads(p.read_text("utf-8")), args.alpha) for p in args.reports),
        key=lambda s: s["rate_hz"],
    )
    references = [summarise(json.loads(p.read_text("utf-8")), args.alpha) for p in args.reference]
    result = {"alpha_per_rate": args.alpha, "rates": summaries, "references": references}
    text = json.dumps(result, indent=1)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8", newline="\n")
    if args.plot:
        plot(summaries, references, args.plot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
