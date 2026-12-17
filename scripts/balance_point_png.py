"""Picture for docs/tracks/smell-balance-point-PLAN.md."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
s = json.load(open("runs/balance-point/summary.json"))
arms = s["arms"]
x = range(len(arms))
lab = [f"{o['left']:g} : {o['right']:g}" for o in arms]
fig, ax = plt.subplots(figsize=(12, 5.2))
for i, o in enumerate(arms):
    c = "#2a78c2" if o["ratio_right_over_left"] < 1 else "#9aa4ad" if o["ratio_right_over_left"] == 1 else "#e0812b"
    ax.bar(i, o["turn_signal"], 0.6, yerr=o["se"], capsize=4, color=c, edgecolor="white", linewidth=2)
    ax.text(i, o["turn_signal"] + o["se"] + 0.15, f"{o['turn_signal']:.1f}", ha="center", fontsize=9)
ax.axhline(0, color="#333", linewidth=0.8)
ax.set_xticks(list(x), lab, fontsize=9)
ax.set_xlabel("Smell level, left antenna : right antenna   (blue = left stronger, grey = equal, orange = right stronger)")
ax.set_ylabel("Turn command, left minus right turn cell\n(spikes in 2 s, 16 runs, bar = 1 standard error)\nabove 0 = turn LEFT, below 0 = turn RIGHT")
ax.set_ylim(-1.5, 7)
ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#ddd", linewidth=0.6); ax.set_axisbelow(True)
ax.set_title("Fly held still, smell on both antennae: on average the brain orders a LEFT turn in every case,\n"
             "even when the right antenna gets 3 times more smell (which reaches its receptors as only ~9% more firing).", fontsize=12)
fig.tight_layout(); fig.savefig("docs/results/2026-12-06-smell-balance-point.png", dpi=130, bbox_inches="tight")
