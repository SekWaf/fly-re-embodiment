"""Picture for docs/tracks/flywire-sides-PLAN.md: turn cells (DNa02) left vs right, male vs female map, held-still smell."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ARMS = ("none", "left", "right", "both")
NAMES = {"none": "no smell", "left": "smell on LEFT\nantenna only", "right": "smell on RIGHT\nantenna only",
         "both": "same smell on\nboth antennae"}


def load(path, level):
    rows = json.loads(Path(path).read_text())["rows"]
    out = {}
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm and abs(r["level"] - level) < 1e-9]
        out[arm] = {s: (np.mean([r[f"DNa02_{s}"] for r in sel]), np.std([r[f"DNa02_{s}"] for r in sel], ddof=1), len(sel))
                    for s in ("left", "right")}
    return out


panels = (("Male map, weak smell", load("runs/sensor-fix/N1/trials.json", 0.044)),
          ("Female map, weak smell", load("runs/flywire-sides/level-0.044/trials.json", 0.044)),
          ("Male map, strong smell", load("runs/sensor-fix/N0/trials.json", 0.17)),
          ("Female map, strong smell", load("runs/flywire-sides/level-0.17/trials.json", 0.17)))
fig, axes = plt.subplots(2, 2, figsize=(13, 8.4), sharey=True)
for ax, (title, data) in zip(axes.T.flat, panels):
    x = np.arange(len(ARMS))
    for k, (side, colour) in enumerate((("left", "#2a78c2"), ("right", "#e08a2c"))):
        m = [data[a][side][0] for a in ARMS]
        s = [data[a][side][1] for a in ARMS]
        ax.bar(x + (k - 0.5) * 0.38, m, 0.36, yerr=s, capsize=3, color=colour, edgecolor="white",
               label=f"{side} turn cell (turns the fly {side})")
    ax.set_xticks(x, [NAMES[a] for a in ARMS], fontsize=9)
    n = data["none"]["left"][2]
    ax.set_title(f"{title} ({n} runs per bar)", fontsize=11)
    ax.grid(axis="y", color="#e3e3e3")
for ax in axes[:, 0]:
    ax.set_ylabel("turn-cell spikes in 2 s\n(mean and spread)")
axes[0, 0].legend(fontsize=9, loc="upper left")
fig.suptitle("Fly held still, smell applied directly to the antennae. The turn cell on the smelled side should fire more.\n"
             "Female map: turn cells fire even with no smell, left more than right; smell on the right lowers both cells instead of raising the right one.",
             fontsize=12)
fig.tight_layout()
fig.savefig("docs/results/2026-12-07-female-map-sides.png", dpi=125, bbox_inches="tight")
