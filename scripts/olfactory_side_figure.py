#!/usr/bin/env python3
"""Figure: does the smelled side reach the steering neurons, and how small a left/right
difference does it survive? Reads olfactory_trace_summary.py outputs.

    uv run --frozen python scripts/olfactory_side_figure.py \\
        --one-sided runs/olf-trace/confirm/summary.json \\
        --contrast runs/olf-contrast/f-0.5/summary.json runs/olf-contrast/f-0.8/summary.json \\
            runs/olf-contrast/f-0.95/summary.json \\
        --plot docs/results/2026-11-24-odor-side.png
"""

import argparse
import json
from pathlib import Path

import numpy as np

SIDE_COLOR = {"odor left": "#2a78d6", "odor right": "#eb6834"}  # categorical 1, 2
LAYER_COLOR = {"odor side": "#1baf7a", "other side": "#eda100"}  # categorical 3, 4


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--one-sided", type=Path, required=True)
    parser.add_argument("--contrast", type=Path, nargs="+", default=[])
    parser.add_argument("--plot", type=Path, required=True)
    args = parser.parse_args()
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    one = json.loads(args.one_sided.read_text("utf-8"))
    groups = [one] + [json.loads(p.read_text("utf-8")) for p in args.contrast]
    groups.sort(key=lambda g: g["settings"]["other_fraction"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.4), width_ratios=(1.2, 1))
    rng = np.random.default_rng(0)
    for i, g in enumerate(groups):
        test = g["steering difference, spikes"]
        for j, (cond, color) in enumerate(SIDE_COLOR.items()):
            y = np.array(test[cond])
            x = i + (j - 0.5) * 0.3 + rng.uniform(-0.06, 0.06, len(y))
            ax1.scatter(
                x,
                y,
                s=34,
                color=color,
                edgecolor="white",
                lw=0.8,
                zorder=3,
                label=f"smell stronger on the {cond.split()[1]}" if i == 0 else None,
            )
        ax1.annotate(
            f"p = {test['p_two_sided']:.2g}",
            (i, 1.01),
            xycoords=("data", "axes fraction"),
            ha="center",
            fontsize=9,
        )
    labels = []
    for g in groups:
        s = g["settings"]
        share = 1 - s["other_fraction"]
        n = len(g["seeds"]["left"])
        labels.append(
            f"{share:.0%} weaker\n{'other side silent' if share == 1 else ''}\n"
            f"{s['rate_hz']:g} Hz, {n} seeds/side"
        )
    ax1.set_xticks(range(len(groups)), labels, fontsize=8.5)
    ax1.axhline(0, color="#999", lw=0.8, ls="--")
    ax1.set_xlim(-0.6, len(groups) - 0.4)
    ax1.set_ylabel("steering spikes, left minus right (0.5 s)")
    ax1.set_xlabel("how much weaker the smell is on the other antenna")
    ax1.set_title("Smelled side reaches the steering neurons, but only for big differences", pad=20)
    ax1.text(
        0.99,
        0.03,
        "real flies turn at 5% (Gaudry 2013)\nfood arena at the start: about 0.5%",
        transform=ax1.transAxes,
        ha="right",
        va="bottom",
        fontsize=8.5,
    )
    ax1.legend(fontsize=8.5, frameon=False, loc="upper right")
    ax1.grid(alpha=0.2, axis="y")

    names = ["relay", "1 step", "2 steps", "3 steps"]
    odor_side, other_side = [], []
    for layer in one["layers"]:
        left = layer["left side neurons, Hz with odor left/right"]
        right = layer["right side neurons, Hz with odor left/right"]
        odor_side.append((left[0] + right[1]) / 2)
        other_side.append((left[1] + right[0]) / 2)
    steer = one["steering Hz with odor left/right"]
    odor_side.append(
        np.mean([(steer[f"{t} left"][0] + steer[f"{t} right"][1]) / 2 for t in ("DNa01", "DNa02")])
    )
    other_side.append(
        np.mean([(steer[f"{t} left"][1] + steer[f"{t} right"][0]) / 2 for t in ("DNa01", "DNa02")])
    )
    names = names[: len(one["layers"])] + ["steering\nDNa01/02"]
    x = np.arange(len(names))
    for offset, (label, values) in zip(
        (-0.2, 0.2), (("odor side", odor_side), ("other side", other_side)), strict=True
    ):
        ax2.bar(
            x + offset,
            values,
            0.38,
            color=LAYER_COLOR[label],
            edgecolor="white",
            lw=2,
            label=f"neurons on the {label} of the brain",
        )
    ax2.set_xticks(x, names)
    ax2.set_ylabel("mean firing rate per neuron (Hz)")
    ax2.set_title("Where the side is carried (smell on one antenna only)", pad=20)
    ax2.legend(fontsize=8.5, frameon=False)
    ax2.grid(alpha=0.2, axis="y")
    s = one["settings"]
    fig.suptitle(
        f"Balanced + 40% brain, relay matched to measurements ({s['variant']} variant, receptor "
        f"output x{s['k']:g}), all six vinegar channels, whole brain, no body",
        fontsize=10.5,
    )
    fig.tight_layout()
    args.plot.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.plot, dpi=130)
    plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
