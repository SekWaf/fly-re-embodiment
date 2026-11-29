#!/usr/bin/env python3
"""Scorecard picture for runs/tunnel: three measures before / during / after the odor pulse.

uv run --frozen python scripts/tunnel_scorecard_png.py docs/results/2026-11-28-tunnel-scorecard.png
uv run --frozen python scripts/tunnel_scorecard_png.py out.png saccade   # model and random with
    the saccade rule (runs/tunnel-saccade); the brain fly from runs/tunnel (it has no such rule)
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tunnel_test as tt

INK, MUTED, GRID, BG = "#1f2328", "#57606a", "#e6e8eb", "#fcfcfb"
SERIES = {  # validated categorical slots 1-3 (dataviz reference palette, light)
    "model": ("#2a78d6", "Published model (stand-in for real flies)"),
    "brain": ("#eb6834", "Brain fly"),
    "random": ("#1baf7a", "Random walker"),
}
MEASURES = [
    ("speed", "Ground speed (mm/s)"),
    ("upwind", "Upwind velocity (mm/s)"),
    ("turn_p", "Turn probability"),
]
WINDOW_LABELS = ["Before odor", "2-3 s into odor", "1-3 s after odor"]


def place_labels(ax, labels) -> None:
    """Direct labels at the right end, pushed apart so they never overlap."""
    lo, hi = ax.get_ylim()
    gap = 0.065 * (hi - lo)
    labels = sorted(labels)
    ys = [y for y, *_ in labels]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    shift = max(0.0, ys[-1] - (hi - gap / 2))
    ys = [y - shift for y in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - gap)
    for (_, text, color, weight, size), y in zip(labels, ys, strict=True):
        ax.text(2.08, y, text, color=color, fontsize=size, va="center", weight=weight)


def main(out: str, study: str = "tunnel") -> None:
    point = json.loads((tt.ROOT / "point.json").read_text("utf-8"))["model"]
    folder, _, seeds = tt.STUDIES[study]
    series = SERIES
    if study == "cx":  # the brain fly with/without the compass model, vs the saccade-rule model
        series = {
            "model": SERIES["model"],
            "braincx": ("#eb6834", "Brain fly with compass model"),
            "brainmeas": ("#8a63d2", "Brain fly without compass model"),
        }
        sac = tt.STUDIES["saccade"]
        roots = {"model": Path(sac[0]), "braincx": Path(folder), "brainmeas": Path(folder)}
        seeds = {"model": sac[2]["model"]} | seeds
    else:
        roots = {w: Path(folder) if w in seeds else tt.ROOT for w in series}
        seeds = {w: seeds.get(w, tt.SEEDS[w]) for w in series}
    data = {w: [tt.trial_measures(roots[w] / f"{w}{s}") for s in seeds[w]] for w in series}
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6), dpi=110, facecolor=BG)
    x = np.arange(3)
    for ax, (key, title) in zip(axes, MEASURES, strict=True):
        ax.set_facecolor(BG)
        ax.plot(
            x,
            [point[w][key] for w in tt.WINDOWS],
            color="#8c959f",
            lw=1.5,
            ls=(0, (4, 3)),
            zorder=1,
        )
        labels = [(point["after"][key], "model, no body", MUTED, "normal", 9)]
        for walker, (color, _) in series.items():
            vals = np.array([[t[w][key] for w in tt.WINDOWS] for t in data[walker]])
            mean = vals.mean(0)
            sem = vals.std(0, ddof=1) / np.sqrt(len(vals))
            ax.errorbar(
                x,
                mean,
                yerr=sem,
                color=color,
                lw=2,
                marker="o",
                ms=8,
                capsize=0,
                mec=BG,
                mew=2,
                zorder=3,
            )
            short = {"braincx": "with compass", "brainmeas": "without"}.get(walker, walker)
            labels.append((mean[2], short, INK, "bold", 10))
        place_labels(ax, labels)
        ax.set_title(title, fontsize=13, color=INK, loc="left", weight="bold")
        ax.set_xticks(x, WINDOW_LABELS, fontsize=10, color=MUTED)
        ax.set_xlim(-0.3, 2.75)
        ax.grid(axis="y", color=GRID, lw=1)
        ax.tick_params(colors=MUTED, length=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        if key == "upwind":
            ax.axhline(0, color="#afb8c1", lw=1)
    handles = [
        plt.Line2D([], [], color=c, lw=2, marker="o", ms=8, mec=BG, mew=2, label=lab)
        for c, lab in series.values()
    ] + [
        plt.Line2D(
            [],
            [],
            color="#8c959f",
            lw=1.5,
            ls=(0, (4, 3)),
            label="Published model without a body (500 runs)",
        )
    ]
    fig.legend(
        handles=handles,
        loc="upper left",
        ncol=4,
        frameon=False,
        fontsize=10,
        bbox_to_anchor=(0.01, 0.995),
        labelcolor=INK,
    )
    n = {w: len(data[w]) for w in series}
    if study == "cx":
        note = (
            "Wind tunnel after Alvarez-Salvado et al. 2018: wind 11.9 cm/s, one 10 s odor pulse. "
            f"Means of {n['model']} published-model runs (saccade turn rule) and "
            f"{n['braincx']} brain-fly runs with and without the compass model (same seeds).\n"
            "Bars = standard error. Both brain-fly arms use the measured steering mapping."
        )
    else:
        note = (
            f"Wind tunnel after Alvarez-Salvado et al. 2018: wind 11.9 cm/s, one 10 s "
            f"odor pulse. Means of {n['model']} model, {n['brain']} brain and {n['random']} "
            "random runs; bars = standard error.\n"
            "Model and random walker are the same before the odor (same seeds)."
            + (
                " Model and random walker turn with the real-fly saccade rule."
                if study == "saccade"
                else ""
            )
        )
    fig.text(
        0.01,
        0.015,
        note,
        fontsize=9.5,
        color=MUTED,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.9))
    fig.savefig(out, facecolor=BG)
    print("saved", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
