"""Picture of the touch-strength sweep (docs/tracks/leg-touch-sweep-PLAN.md). Data: runs/leg-touch-sweep/score.json.
Out: docs/results/2026-12-08-leg-touch-strength.png"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.load(open("runs/leg-touch-sweep/score.json"))["arms"]
ks = ["0.0", "0.1", "0.25", "0.5", "1.0"]
labels = ["0%", "10%", "25%", "50%", "100%\n(borrowed value)"]
m = [d[k]["DNa02_mean_hz"]["mean"] for k in ks]
s = [d[k]["DNa02_mean_hz"]["sd"] for k in ks]
fig, ax = plt.subplots(figsize=(9, 5.6), dpi=130)
ax.axhspan(6.14, 26.25, color="#2e9e5b", alpha=0.10, lw=0, zorder=0)
ax.axhline(19.91, color="#2e9e5b", lw=1.5, ls="--", zorder=0)
ax.text(-0.4, 20.5, "real walking fly: median 20/s (shaded: range 6-26, 5 cells)", color="#2e9e5b", fontsize=9)
ax.bar(range(5), m, 0.6, yerr=s, color="#2a78c4", edgecolor="white", capsize=4, zorder=2)
for i, v in enumerate(m):
    ax.text(i, v + 1.3, f"{v:.1f}", ha="center", fontsize=9)
ax.set_xticks(range(5)); ax.set_xticklabels(labels)
ax.set_xlabel("strength of the front-leg touch signal")
ax.set_ylabel("turn cell firing (average of left and right), spikes/s")
ax.set_ylim(0, 34)
ax.spines[["top", "right"]].set_visible(False)
ax.set_title("How much the turn cells' walking firing depends on the borrowed touch strength", fontsize=11, loc="left")
fig.text(0.01, 0.01, "Fly held still, the same replayed walking leg movements in every bar; joint sensors always on; no smell, no wind, no push.\n"
         "12 runs per bar (line = spread). Planned and reviewed before running; result reviewed by a second agent.",
         fontsize=8.3, color="#444")
plt.tight_layout(rect=(0, 0.06, 1, 1))
plt.savefig("docs/results/2026-12-08-leg-touch-strength.png")
print("ok")
