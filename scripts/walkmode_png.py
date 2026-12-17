"""Picture for docs/tracks/walkmode-wind-PLAN.md."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

s = json.load(open("runs/walkmode/score.json"))
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw={"width_ratios": [1.5, 1]})
ax = axes[0]
conds = [("off/0", "turn cells quiet\n(model as is)\nno smell"), ("off/0.044", "turn cells quiet\n(model as is)\nfood smell"),
         ("on/0", "turn cells at real\nwalking rate\nno smell"), ("on/0.044", "turn cells at real\nwalking rate\nfood smell")]
for i, (k, lab) in enumerate(conds):
    h = s["H"][k]
    col = "#2a78c2" if k.startswith("on") else "#9aa4ad"
    ax.bar(i, h["mean"], 0.6, yerr=h["sd"], capsize=4, color=col, edgecolor="white")
    ax.plot(np.full(8, i) + np.linspace(-0.18, 0.18, 8), h["values"], "o", ms=4, color="black", alpha=0.6)
ax.axhline(0, color="#666", lw=0.8)
ax.axhline(20, color="#c0392b", lw=1, ls="--"); ax.set_ylim(-4, 23)
ax.text(3.45, 20.6, "pass bar (20)", color="#c0392b", ha="right", fontsize=9)
ax.set_xticks(range(4), [c[1] for c in conds], fontsize=9)
ax.set_ylabel("(turn in left wind - turn in right wind) / 2, deg/s\nbar = mean and spread, dots = 8 seeds")
ax.set_title("Wind from the left vs the right: held-still brain's turn (+ = toward the wind side)", fontsize=10.5)
ax.grid(axis="y", color="#e3e3e3")
ax = axes[1]
lab = ["no smell", "food smell"]
for j, drive in enumerate(("off", "on")):
    for side, off, col in (("left", -0.2, "#2a78c2"), ("right", 0.2, "#e08a2c")):
        m = [s["input"][f"DNa02_{side}_hz {drive}/{o}/off"]["mean"] for o in ("0", "0.044")]
        ax.bar(np.arange(2) + j * 2.6 + off, m, 0.38, color=col, label=f"{side} turn cell" if j == 0 else None, zorder=2)
ax.axhspan(6, 26, color="#2ecc71", alpha=0.12, label="real walking fly (6-26)", zorder=0)
ax.set_xticks([0, 1, 2.6, 3.6], ["quiet\nno smell", "quiet\nfood smell", "walking rate\nno smell", "walking rate\nfood smell"], fontsize=9)
ax.set_ylabel("turn-cell firing, spikes per second (no wind)")
ax.set_title("Turn cells: model as is vs lifted to real rate", fontsize=11)
ax.legend(fontsize=8.5, loc="upper left"); ax.grid(axis="y", color="#e3e3e3")
fig.suptitle("Exploratory, not adopted. With turn cells at the measured walking rate, wind now changes the turn: left wind pushes it\n"
             "left in nearly every run, right wind does little. A third of the pass bar; smell makes no difference. FAIL.", fontsize=12)
fig.tight_layout()
fig.savefig("docs/results/2026-12-08-walking-mode-wind.png", dpi=125, bbox_inches="tight")
