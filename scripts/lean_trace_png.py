"""Owner picture: lean trace, fly held still (2026-12-10, docs/tracks/lean-trace-PLAN.md)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.load(open("runs/lean-trace/score.json"))
L, R = "#2a6fdb", "#e07b00"
arms = [("on", "Today's version\n(left missing cells mirrored in)"),
        ("swapL", "Test: both antennae get copies\nof the RIGHT antenna's smell cells"),
        ("swapR", "Test: both antennae get copies\nof the LEFT antenna's smell cells")]
fig, ax = plt.subplots(figsize=(12, 6.2))
for k, (arm, _) in enumerate(arms):
    for j, (key, c, lab) in enumerate((("T_left", L, "smell on LEFT antenna only"),
                                       ("T_right", R, "smell on RIGHT antenna only"))):
        m, s = d[arm][key]["mean"], d[arm][key]["sd"]
        x = k + (j - 0.5) * 0.36
        ax.bar(x, m, 0.34, yerr=s, capsize=4, color=c, label=lab if k == 0 else None)
        ax.text(x, m + s + 3, f"{m:.0f}", ha="center", fontsize=11)
ax.set_xticks(range(3), [a[1] for a in arms], fontsize=11)
ax.set_ylabel("vinegar relay-cell spikes in 1.5 s (both brain halves)", fontsize=11)
ax.set_ylim(0, 165)
ax.legend(loc="upper left", fontsize=11, framealpha=1)
ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("Tracing the right-side lean, fly held still: copying the RIGHT antenna to both sides removes it; copying the LEFT does not",
             fontsize=12.5)
fig.text(0.5, 0.015,
         "Spikes above the no-smell baseline; 6 runs per bar (mean and sample spread); the same smell strength on one antenna at a time.\n"
         "Smell cells per antenna: 1,357 / 1,343 today; 1,343 / 1,343 right-copied; 883 / 883 left-copied (cell count changes too).\n"
         "Pre-set rule verdict: MIXED, cause not located. Walking not tested.",
         ha="center", fontsize=10.5)
fig.tight_layout(rect=(0, 0.11, 1, 0.94))
fig.savefig("docs/results/2026-12-10-lean-trace-held-still.png", dpi=110)
