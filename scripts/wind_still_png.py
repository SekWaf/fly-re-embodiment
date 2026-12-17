"""Picture for docs/tracks/wind-still-PLAN.md: held-still fly, turn request by wind direction, per gain."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

run = Path(sys.argv[1])
out = Path(sys.argv[2])
score = json.loads((run / "score.json").read_text(encoding="utf-8"))["scores_by_gain_hz"]
gains = sorted(score, key=float)
winds = ("off", "left", "right", "front", "rear")
label = {"off": "no wind", "left": "wind from\nLEFT", "right": "wind from\nRIGHT",
         "front": "wind from\nahead", "rear": "wind from\nbehind"}
fig, axes = plt.subplots(1, len(gains), figsize=(5.2 * len(gains), 4.8), sharey=True)
axes = np.atleast_1d(axes)
for ax, gain in zip(axes, gains):
    g = score[gain]
    ax.axhline(0, color="#666", lw=0.8)
    if "yaw_arms_deg_s" not in g:
        ax.text(0.5, 0.5, f"{g['status']}:\nwind cells did not\nrespond as planned", ha="center",
                va="center", transform=ax.transAxes, fontsize=12)
    else:
        x = np.arange(len(winds))
        for k, (odor, colour, name) in enumerate((("0", "#9aa4ad", "no smell"),
                                                  ("0.044", "#2a78c2", "food smell"))):
            m = [g["yaw_arms_deg_s"][f"{odor}/{w}"]["mean"] for w in winds]
            s = [g["yaw_arms_deg_s"][f"{odor}/{w}"]["sd"] for w in winds]
            ax.bar(x + (k - 0.5) * 0.38, m, 0.36, yerr=s, color=colour, capsize=3,
                   label=name, edgecolor="white", linewidth=1)
        ax.set_xticks(x, [label[w] for w in winds], fontsize=9)
    verdict = {"pass": "PASS", "fail": "FAIL", "uninterpretable": "NOT READABLE"}[g["status"]]
    ax.set_title(f"Wind cell drive {float(gain):g} spikes/s per cell: {verdict}", fontsize=11)
    ax.grid(axis="y", color="#e3e3e3")
axes[0].set_ylabel("turn order (deg/s), + = turn left\nbars = 8 seeds, mean and spread")
axes[0].legend(fontsize=9, loc="upper right")
fig.suptitle("Held-still fly: does the brain turn into the wind (to the left when wind comes from the left)?\n"
             "Pass needs: left wind -> left turn, right wind -> right turn, and stronger with food smell.",
             fontsize=12)
fig.tight_layout()
fig.text(0.5, -0.04, "The wind signal reached the brain's wind cells on the correct side in every case (all input checks passed); "
         "the turn cells did not follow it\n"
         "(no consistent turn either way: every left-vs-right difference is within the seed-to-seed spread).\n"
         "With food smell and no wind the average turn is slightly leftward (+6.8, spread 7.1: within noise). "
         "'No wind' bars are the same runs in all three panels.", ha="center", va="top", fontsize=10)
fig.savefig(out, dpi=130, bbox_inches="tight")
