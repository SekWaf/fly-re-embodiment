import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = json.load(open("runs/new-approach/gain_lean.json"))
fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), sharey=True)
for ax, (key, label) in zip(axes, (("None", "No smell"), ("left", "Smell on LEFT antenna"), ("right", "Smell on RIGHT antenna"))):
    x = range(len(d))
    ax.bar([i - 0.2 for i in x], [r[key]["DNa02_L"] for r in d], 0.4, color="#2a6fdb", label="left turn cell")
    ax.bar([i + 0.2 for i in x], [r[key]["DNa02_R"] for r in d], 0.4, color="#e07b00", label="right turn cell")
    ax.set_xticks(list(x)); ax.set_xticklabels([str(r["g"]) for r in d]); ax.set_title(label, fontsize=13)
    ax.set_xlabel("one overall connection strength for the whole brain"); ax.grid(axis="y", color="#eee")
axes[0].set_ylabel("turn-cell firing (spikes/s)"); axes[0].legend(fontsize=10)
fig.suptitle("Same wiring, one overall strength, six settings: no setting makes smell on EITHER side drive the turn cell on its own side.\n"
             "Left smell favours the left cell only at 0.08 (1.25 vs 0 spikes/s); right smell favours the right cell only at 0.02 (168 vs 49).\n"
             "Simple model of the whole male brain, fly held still, one smell dose, end of 0.4 s; observation, not a test", fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.84)); fig.savefig("docs/results/2026-12-11-one-strength-turn-cells.png", dpi=110)
