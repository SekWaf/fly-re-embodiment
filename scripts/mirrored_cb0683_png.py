#!/usr/bin/env python3
"""Picture for docs/tracks/mirrored-cb0683-PLAN.md: turn-cell spikes per smell arm, before/after."""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/mirror-cb0683")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/results/2026-12-06-mirrored-cb0683.png")
ARMS = [("none", "No smell"), ("left", "Smell on LEFT\nantenna only"),
        ("right", "Smell on RIGHT\nantenna only"), ("both", "Same smell on\nBOTH antennae")]
LEFT, RIGHT = "#2a78c2", "#e0812b"


def load(folder):
    rows = json.loads((root / folder / "trials.json").read_text(encoding="utf-8"))["rows"]
    return {(arm, side): np.array([r[f"DNa02_{side}"] for r in rows if r["arm"] == arm], float)
            for arm, _ in ARMS for side in ("left", "right")}


fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
for ax, (folder, title) in zip(axes, [("baseline", "Published male brain map\n(right CB0683 missing)"),
                                       ("mirrored", "With mirrored right CB0683 added")]):
    d = load(folder)
    x = np.arange(len(ARMS))
    for off, side, color, name in ((-0.18, "left", LEFT, "Left turn cell"), (0.18, "right", RIGHT, "Right turn cell")):
        m = [d[(a, side)].mean() for a, _ in ARMS]
        se = [d[(a, side)].std(ddof=1) / np.sqrt(len(d[(a, side)])) for a, _ in ARMS]
        bars = ax.bar(x + off, m, 0.34, yerr=se, color=color, capsize=3, label=name,
                      edgecolor="white", linewidth=2)
        for b, v, e in zip(bars, m, se):
            ax.text(b.get_x() + b.get_width() / 2, v + e + 0.12, f"{v:.1f}", ha="center", fontsize=9, color="#333")
    ax.set_xticks(x, [lbl for _, lbl in ARMS], fontsize=10)
    ax.set_title(title, fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#ddd", linewidth=0.6)
    ax.set_axisbelow(True)
axes[0].set_ylabel("Turn-cell (DNa02) spikes in 2 s\n(mean of 16 runs, bar = 1 standard error)")
axes[0].legend(frameon=False, loc="upper left")
axes[0].set_ylim(0, 8)
fig.suptitle("Fly held still, smell set directly at each antenna. Adding the missing right cell makes the right\n"
             "turn cell answer right-side smell (about half as strongly), but equal smell still drives only the left.",
             fontsize=12, y=1.02)
fig.tight_layout()
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=130, bbox_inches="tight")
print(out)
