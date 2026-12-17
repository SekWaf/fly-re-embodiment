"""Owner picture: smell receptor wiring per antenna, male vs female map (2026-12-10)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

d = json.load(open("runs/smell-sides/audit.json"))
rows = d["vinegar_types"][:12]
names = [r["type"] for r in rows]
x = np.arange(len(rows))
L, R = "#2a6fdb", "#e07b00"
fig, axes = plt.subplots(1, 2, figsize=(15, 6.4), sharey=False)
for ax, (key, title) in zip(axes, [("male", "Male brain map (the one our fly uses)"), ("female", "Female brain map")]):
    l = [r[f"{key}_syn_L"] / 1000 for r in rows]; rr = [r[f"{key}_syn_R"] / 1000 for r in rows]
    ax.bar(x - 0.2, l, 0.38, color=L, label="left antenna")
    ax.bar(x + 0.2, rr, 0.38, color=R, label="right antenna")
    ax.set_xticks(x, names, rotation=45, fontsize=10)
    ratio = d[key]["vinegar_weighted_synapses_R_over_L"]
    cells = d[key]["cells_by_side"]
    cl = cells.get("L", cells.get("left")); cr = cells.get("R", cells.get("right"))
    ax.set_title(f"{title}\nsmell cells: left {cl}, right {cr}; vinegar-weighted right/left = {ratio:.2f}", fontsize=12)
    ax.grid(axis="y", color="#eeeeee"); ax.set_axisbelow(True)
axes[0].set_ylabel("connections from smell cells into the brain (thousands)", fontsize=11)
axes[0].legend(fontsize=10)
fig.suptitle("The male map's left antenna is under-traced; the female map's antennae are balanced\n"
             "Bars: the 12 smell-cell types that respond most to vinegar (strongest left)", fontsize=14)
fig.text(0.5, 0.01, "Male map: another 409 smell cells have no side recorded; they are mostly hard-to-trace fragments whose antenna can't be told (tracing notes point both ways).\n"
         "The two maps count connections differently, so compare left with right within each map. In the model those 409 are silent.\n"
         " Real flies: about equal per antenna (one fully traced type: 27 left, 26 right). Arena left/right smell differences are 1-13%; the map's own gap is 41%.",
         ha="center", fontsize=10.5)
fig.tight_layout(rect=(0, 0.09, 1, 0.95))
fig.savefig("docs/results/2026-12-10-smell-cells-per-antenna.png", dpi=110)
