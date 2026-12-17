"""Picture for docs/tracks/steer-pilot-PLAN.md: top-down walking paths per food layout."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path("runs/steer-pilot/results")
SEEDS = (24200, 24201, 24202, 24203)
FOOD = {"left": (0, 12), "right": (0, -12), "ahead": (12, 0), "behind": (-12, 0)}
TITLE = {"left": "Food to the LEFT", "right": "Food to the RIGHT", "ahead": "Food AHEAD", "behind": "Food BEHIND"}
ARMS = (("active", "smells the food", "#2a78c2", 1.8), ("no-yaw", "smells it, turn orders cut", "#e08a2c", 1.2),
        ("blind", "cannot smell", "#8a8f96", 1.2))

SCORE = json.loads((ROOT / "score.json").read_text())
NEEDED = {"left": "+90", "right": "-90", "ahead": "0", "behind": "180"}
fig, axes = plt.subplots(1, 4, figsize=(16, 4.9))
for ax, bearing in zip(axes, FOOD):
    for arm, label, colour, lw in ARMS:
        for i, seed in enumerate(SEEDS):
            rows = [json.loads(x) for x in (ROOT / f"{arm}-{seed}-{bearing}" / "trace.jsonl").read_text().splitlines()]
            xy = [r["position_mm"][:2] for r in rows]
            x0, y0 = xy[0]
            ax.plot([p[0] - x0 for p in xy], [p[1] - y0 for p in xy], color=colour, lw=lw, alpha=0.9,
                    label=label if i == 0 else None)
    g = SCORE["groups"][f"active-{bearing}"]
    turned = g['yaw_deg']
    fx, fy = FOOD[bearing]
    ax.plot(fx, fy, "o", ms=14, color="#f2c14e", mec="#9a7a1c", label="food")
    ax.annotate("", xy=(2.2, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color="black", lw=1.5))
    ax.plot(0, 0, "ks", ms=5, label="start (arrow = facing)")
    ax.set_xlim(-14, 14); ax.set_ylim(-14, 14); ax.set_aspect("equal")
    ax.set_title(f"{TITLE[bearing]}\nsmelling flies turned {turned['mean']:+.0f}° (spread {turned['sd']:.0f}°); needed {NEEDED[bearing]}°", fontsize=10.5)
    ax.set_xlabel("mm (forward)"); ax.grid(color="#e3e3e3", lw=0.6)
axes[0].set_ylabel("mm (left)")
axes[0].legend(loc="lower left", fontsize=8.5, framealpha=0.95)
fig.suptitle("Walking fly, 8 s, 4 runs per line colour. Smell makes it walk, but it keeps going the way it faced:\n"
             "it does not turn toward food on the left or the right.", fontsize=13)
fig.tight_layout()
fig.savefig("docs/results/2026-12-07-steer-pilot-paths.png", dpi=130, bbox_inches="tight")
