"""Picture for docs/tracks/low-level-balance-PLAN.md."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
s = json.load(open("runs/low-balance/summary.json"))
arms = s["arms"]
lab = {"L0.132_R0": "left only", "both": "equal"}
fig, ax = plt.subplots(figsize=(12, 5.4))
for i, o in enumerate(arms):
    r = o["ratio_right_over_left"]
    c = "#2a78c2" if r < 1 else "#9aa4ad" if r == 1 else "#e0812b"
    ax.bar(i, o["turn_signal"], 0.6, yerr=o["se"], capsize=4, color=c, edgecolor="white", linewidth=2)
    y = o["turn_signal"] + (o["se"] + 0.2 if o["turn_signal"] >= 0 else -o["se"] - 0.55)
    ax.text(i, y, f"{o['turn_signal']:.1f}", ha="center", fontsize=10)
names = []
for o in arms:
    if o["left"] == 0:
        names.append("RIGHT only")
    elif o["right"] == 0:
        names.append("LEFT only")
    elif o["left"] == o["right"]:
        names.append("equal")
    elif o["left"] > o["right"]:
        names.append(f"left {o['left'] / o['right']:.0f}x stronger")
    else:
        names.append(f"right {o['right'] / o['left']:.0f}x stronger")
ax.set_xticks(range(len(arms)), [f"{n}\n({o['left']:g} : {o['right']:g})" for n, o in zip(names, arms)], fontsize=10)
ax.axhline(0, color="#333", linewidth=0.8)
ax.set_ylabel("Turn command, left minus right turn cell\n(spikes in 2 s, 16 runs, bar = 1 standard error)\nabove 0 = turn LEFT, below 0 = turn RIGHT")
ax.set_ylim(-3.5, 9.5)
ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#ddd", linewidth=0.6); ax.set_axisbelow(True)
ax.set_title("Fly held still, weaker smell. The turn command falls a little as right smell rises and climbs as left smell rises,\n"
             "but a built-in lean to the left wins: the only right turn tested was with smell on the right antenna alone.", fontsize=12)
fig.tight_layout(); fig.savefig("docs/results/2026-12-06-low-level-balance.png", dpi=130, bbox_inches="tight")
