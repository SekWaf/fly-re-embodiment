"""All 80 development trajectories, no cherry-picking. Run after body3.py."""

import csv
import json
import os
from pathlib import Path

for k in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[k] = "1"
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

BASE = Path(__file__).resolve().parent / "dev3" / "ja"
ARM = {
    "active": ("#006850", "Intact"),
    "blind": ("#c56a27", "Smell blocked"),
    "no_wind": ("#3156b5", "Wind input blocked"),
    "no_yaw": ("#80766c", "Steering cut"),
    "no_taste": ("#9a459e", "Sugar input blocked"),
}


def draw():
    with (BASE / "body13.csv").open() as f:
        table = {(int(r["donor"]), int(r["deg"]), r["arm"]): r for r in csv.DictReader(f)}
    assert len(table) == 80
    fig, panels = plt.subplots(4, 4, figsize=(12, 11))
    fig.subplots_adjust(top=0.862, bottom=0.117, left=0.067, right=0.983, hspace=0.22, wspace=0.13)
    fig.text(
        0.047,
        0.961,
        "Development walks     /     8 mm to sugar, plume tilted 13°",
        fontsize=18,
        fontweight="bold",
    )
    fig.text(
        0.047,
        0.934,
        "One body per donor, 3 s each. Black arrow: start. Gold disk: sugar. Star on endpoint: stopped meal at some point in the walk.",
        fontsize=10,
    )
    fig.legend(
        [Line2D([0], [0], color=color, lw=2) for color, _ in ARM.values()],
        [label for _, label in ARM.values()],
        frameon=False,
        ncol=5,
        loc="upper left",
        bbox_to_anchor=(0.04, 0.931),
    )
    for col, angle in enumerate((60, -60, 11, 171)):
        panels[0, col].set_title(f"{angle:+}°", fontweight="bold")
        paths = []
        for row, d in enumerate((31, 32, 33, 34)):
            panel = panels[row, col]
            seed = 88200 + d
            for arm in reversed(list(ARM)):
                entry = table[d, angle, arm]
                color = ARM[arm][0]
                trial = json.loads(
                    (BASE / "walk" / f"ja{d}-{seed}-8-{angle}-150-13-{arm}.json").read_text()
                )
                assert trial["sha"] == entry["sha"]
                origin = np.array(trial["initial"]["position_mm"][:2])
                food = trial["target"] - origin
                xy = np.vstack([origin] + [r["xy"] for r in trial["rows"]]) - origin
                paths.append(xy)
                panel.plot(*xy.T, lw=1.8 if arm == "active" else 1, color=color)
                panel.scatter(*xy[-1], s=10, c=color, zorder=4)
                if int(entry["stopped"]):
                    panel.scatter(
                        *xy[-1],
                        s=100,
                        c=color,
                        edgecolor="white",
                        linewidth=0.7,
                        marker="*",
                        zorder=6,
                    )
            panel.add_patch(plt.Circle(food, 1.5, color="#f4c558", zorder=-1, alpha=0.7))
            panel.scatter(0, 0, marker=">", s=35, c="black", zorder=5)
            if col == 0:
                panel.set_ylabel(f"Donor {d}", fontsize=11, fontweight="bold")
            panel.spines[["top", "right"]].set_visible(False)
            panel.grid(alpha=0.14)
            panel.tick_params(labelsize=7, length=2)
        bounds = np.vstack([*paths, food - 2, food + 2])
        low = bounds.min(0) - 1
        high = bounds.max(0) + 1
        center = (high + low) / 2
        # Use one spatial scale within a starting direction, matched across donors.
        side = max((high - low) / [1.2, 1]) * 0.5
        for panel in panels[:, col]:
            panel.set_xlim(center[0] - 1.2 * side, center[0] + 1.2 * side)
            panel.set_ylim(center[1] - side, center[1] + side)
            panel.set_aspect("equal")
    fig.text(
        0.067,
        0.060,
        "Coordinates in mm relative to release; rightward = initial heading, upward = left. Scale is shared within columns, not between columns.",
        fontsize=10,
    )
    fig.text(
        0.067,
        0.036,
        "Arms can overlap. All donors and starting layouts here were used for development. See body13.csv for contact and actuator counts.",
        fontsize=10,
    )
    fig.savefig(BASE / "walks.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    draw()
