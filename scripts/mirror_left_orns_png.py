"""Owner picture: held-still check of the mirrored left smell cells (2026-12-10)."""
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.load(open("runs/mirror-left-orns/results/score1.json"))["arms"]
L, R = "#2a6fdb", "#e07b00"
fig, axes = plt.subplots(1, 3, figsize=(16, 6))
def ms(arm, stim, kind, side):
    v = d[arm]["spikes"][stim][kind][side]; return v["mean"], v["sd"]

ax = axes[0]
for k, arm in enumerate(("off", "on")):
    for j, (side, c) in enumerate((("left", L), ("right", R))):
        m, s = ms(arm, "none", "ORN", side)
        ax.bar(k + (j - 0.5) * 0.36, m / 1000, 0.34, yerr=s / 1000, color=c, label=f"{side} antenna" if k == 0 else None)
ax.set_xticks([0, 1], ["before (as traced)", "with mirrored left cells"])
ax.set_ylabel("smell-cell spikes in 1.5 s, no smell (thousands)")
ax.set_title("1. Input: the two antennae are now equal", fontsize=12)
ax.legend(loc="lower center", framealpha=1)

for ax, arm, title in ((axes[1], "off", "2. Brain's first smell relay, before"), (axes[2], "on", "3. Same, with mirrored left cells")):
    for k, stim in enumerate(("left", "right")):
        for j, (side, c) in enumerate((("left", L), ("right", R))):
            m, s = ms(arm, stim, "PN", side)
            ax.bar(k + (j - 0.5) * 0.36, m, 0.34, yerr=s, color=c, label=f"{side} brain half" if k == 0 else None)
    ax.set_xticks([0, 1], ["smell on LEFT antenna only", "smell on RIGHT antenna only"])
    ax.set_ylabel("vinegar relay-cell spikes in 1.5 s")
    ax.set_ylim(0, 75)
    ax.set_title(title, fontsize=12)
    ax.legend(loc="upper left")
fig.suptitle("Mirrored left smell cells, fly held still: input balanced, but right-side smell still drives the brain far more (pre-set rule: FAIL)",
             fontsize=13.5)
fig.text(0.5, 0.01, "6 runs per bar (mean and spread). Smell at about the arena level. The walking test was set to run only if this check passed, so it did not run.\n"
         "Right-antenna smell wakes relay cells on BOTH halves of the brain; left-antenna smell mostly its own half. Turn cells: a few spikes only, no consistent left/right answer.",
         ha="center", fontsize=10.5)
fig.tight_layout(rect=(0, 0.07, 1, 0.94))
fig.savefig("docs/results/2026-12-10-mirrored-left-smell-cells.png", dpi=110)
