"""Render all r10 trajectories and active timelines after inspect_walks.py. Headless."""

import json
import os
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent
COLORS = {
    "active": "#006259",
    "blind": "#cb642b",
    "no_wind": "#4869b8",
    "no_taste": "#80348b",
    "no_yaw": "#807564",
}
LABELS = ["Intact", "No odor", "No wind input", "No taste", "No differential drive"]
MEAL = "#ae1a3c"


def draw(name, angles):
    episodes = json.loads((ROOT / (name + ".episodes.json")).read_text())
    fig, ax = plt.subplots(
        len(angles),
        2,
        figsize=(10, 2.65 * len(angles) + 1.7),
        gridspec_kw={"width_ratios": [1.15, 1]},
    )
    for i, angle in enumerate(angles):
        panel, timeline = ax[i]
        active = None
        arms = list(COLORS) if name == "r10" and abs(angle) == 60 else list(COLORS)[:3]
        for arm in reversed(arms):
            key = f"{name}-81101-6-{angle}-150-{arm}"
            d = json.loads((ROOT / "fleet" / (key + ".json")).read_text())
            episode = episodes[key]
            assert episode["metrics"]["windows"] == sum(r["meal"] for r in d["rows"])
            origin = np.array(d["initial"]["position_mm"][:2])
            food = d["target"] - origin
            xy = np.vstack([origin] + [row["xy"] for row in d["rows"]]) - origin
            color = COLORS[arm]
            linewidth = 2 if arm == "active" else 1.15
            panel.plot(*xy.T, color=color, lw=linewidth)
            panel.scatter(*xy[-1], color=color, s=18)
            if episode["metrics"]["windows"]:
                panel.scatter(
                    *xy[-1],
                    marker="*",
                    color=MEAL,
                    s=88,
                    edgecolor="white",
                    linewidth=0.55,
                    zorder=6,
                )
            if arm == "active":
                active = d
        panel.add_patch(
            plt.Circle(food, 1.5, facecolor="#fbe3a5", edgecolor="#daac40", lw=1, zorder=-1)
        )
        panel.scatter(0, 0, s=45, c="#16242e", marker=">", zorder=5)
        panel.set_aspect("equal", adjustable="datalim")
        panel.set_ylabel("Leftward (mm)")
        panel.set_title(
            f"{angle:+}°  ·  Center trajectories", loc="left", fontsize=11, fontweight="bold"
        )
        r = active["rows"]
        x = np.arange(150) * 0.02
        timeline.plot(x, [a["pump_integral"] for a in r], color=COLORS["active"], lw=1.6)
        timeline.axhline(3, color="#73808c", lw=0.8, ls="--")
        for j, (label, mask, color) in enumerate(
            [
                ("Foot", [bool(a["feet"]) for a in r], "#bd891a"),
                ("Mouth", [a["wet"] for a in r], "#3c73bb"),
                ("Meal", [a["meal"] for a in r], MEAL),
            ]
        ):
            timeline.bar(
                x[np.array(mask)],
                0.56,
                bottom=10.9 - j * 0.9,
                width=0.02,
                align="edge",
                color=color,
            )
            timeline.text(0.035, 11.15 - j * 0.9, label, color=color, fontsize=8, va="center")
        timeline.set(xlim=(0, 3), ylim=(-0.1, 11.75), yticks=[0, 1, 2, 3, 4, 5, 6, 7, 8])
        timeline.set_title(
            "Intact  ·  Pump integral (spike equivalents)",
            loc="left",
            fontsize=11,
            fontweight="bold",
        )
        for a in (panel, timeline):
            a.spines[["top", "right"]].set_visible(False)
            a.tick_params(labelsize=8)
            a.grid(alpha=0.13)
            a.set_axisbelow(True)
    ax[-1, 0].set_xlabel("Forward along initial heading (mm)")
    ax[-1, 1].set_xlabel("Time from release (s)")
    short = len(angles) == 2
    fig.subplots_adjust(
        top=0.81 if short else 0.87,
        bottom=0.14 if short else 0.095,
        left=0.08,
        right=0.96,
        hspace=0.51,
        wspace=0.23,
    )
    fig.text(0.07, 0.965, "Turning and feeding  /  " + name, weight="bold", fontsize=17)
    fig.text(
        0.07,
        0.933 if short else 0.943,
        "Development observation only: donor 30, body 81101, 6 mm. Each panel shows one run per arm.",
        fontsize=10,
    )
    handles = [Line2D([0], [0], color=c, lw=2) for c in COLORS.values()]
    count = 5 if name == "r10" and any(abs(a) == 60 for a in angles) else 3
    fig.legend(
        handles[:count],
        LABELS[:count],
        loc="upper left",
        ncol=5,
        bbox_to_anchor=(0.06, 0.92 if short else 0.935),
        frameon=False,
        fontsize=9,
    )
    fig.text(
        0.07,
        0.024,
        "Gold disk: sugar. Star on endpoint: at least one meal during trial. Dashed: pump threshold; meal also needs physical contact.",
        fontsize=9,
    )
    fig.savefig(ROOT / (name + "-walks.png"), dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    draw("r10", [60, -60, 15, -15])
    draw("r11", [60, -60])
