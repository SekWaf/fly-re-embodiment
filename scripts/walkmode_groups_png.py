"""Picture for docs/tracks/walkmode-groups-PLAN.md."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

s = json.load(open("runs/walkmode-groups/score.json"))
fig, axes = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw={"width_ratios": [1.5, 1]})
ax = axes[0]
items = [("left antenna\nE wind cells", "E_left", "#e08a2c"), ("right antenna\nE wind cells", "E_right", "#2a78c2"),
         ("left antenna\nC wind cells", "C_left", "#f2c08f"), ("right antenna\nC wind cells", "C_right", "#8fbce6"),
         ("both E\n(wind ahead)", "matched_front", "#888")]
for i, (lab, k, c) in enumerate(items):
    v = s["shift"][k]
    ax.bar(i, v["mean"], 0.6, yerr=v["sd"], capsize=4, color=c)
    ax.text(i, -47, f"{v['neg']}/12 runs turn right", ha="center", fontsize=8.5, color="#444")
ax.axhline(0, color="#666", lw=0.8)
ax.set_xticks(range(len(items)), [i[0] for i in items], fontsize=9)
ax.set_ylabel("change in turn vs no wind, deg/s (+ = left, - = right)\nbar = mean and spread, 12 runs")
ax.set_ylim(-50, 16); ax.grid(axis="y", color="#e8e8e8")
ax.set_title("Same total wind input to each group: only the left antenna's E cells turn the brain", fontsize=10.5)
ax = axes[1]
labels = ["left antenna", "right antenna"]
tot = [472530, 171888]; per = [1759, 1153]
ax.bar([0, 1], [t / 1000 for t in tot], 0.55, color=["#e08a2c", "#2a78c2"])
for i, (t, p) in enumerate(zip(tot, per)):
    ax.text(i, t / 1000 + 8, f"{t/1000:.0f}k contacts\n(E cells: {p:,} each)", ha="center", fontsize=9)
ax.set_xticks([0, 1], labels); ax.set_ylim(0, 560)
ax.set_ylabel("outgoing contacts of all antenna sensory cells (thousands)")
ax.set_title("Male map: the right antenna is only partly traced", fontsize=10.5)
ax.grid(axis="y", color="#e8e8e8")
fig.suptitle("Held still, turn cells at walking rate, food smell. In this test wind turned the brain only through the left antenna's E cells,\n"
             "so it steers toward wind from the right but not from the left. The right antenna is only partly traced in the male map: a likely cause, not yet tested. Exploratory; nothing adopted.", fontsize=11)
fig.tight_layout()
fig.savefig("docs/results/2026-12-08-wind-cell-groups.png", dpi=120, bbox_inches="tight")
print("ok")
