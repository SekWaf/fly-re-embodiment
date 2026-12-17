"""Picture for docs/tracks/dp1m-balance-PLAN.md."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
s = json.load(open("runs/dp1m-test/summary.json"))
names = [("A", "Unchanged"), ("B", "Right DP1m receptors\nraised to match left"),
         ("C", "Left DP1m receptors\nlowered to match right"), ("D", "Control: right DM1\nreceptors raised")]
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for i, (k, lbl) in enumerate(names):
    m, e = s[k]["lean"]
    ax[0].bar(i, m, 0.6, yerr=e, capsize=4, color="#2a78c2" if k != "D" else "#9aa4ad", edgecolor="white", linewidth=2)
    ax[0].text(i, m + e + 0.15, f"{m:.1f}", ha="center", fontsize=10)
    L, R = s[k]["CB0683_L_R"]
    ax[1].bar(i - 0.18, L, 0.34, color="#2a78c2", edgecolor="white", linewidth=2, label="Left CB0683 (left smell)" if i == 0 else None)
    ax[1].bar(i + 0.18, R, 0.34, color="#e0812b", edgecolor="white", linewidth=2, label="Right CB0683 (right smell)" if i == 0 else None)
    ax[1].text(i - 0.18, L + 1, f"{L:.0f}", ha="center", fontsize=9); ax[1].text(i + 0.18, R + 1, f"{R:.0f}", ha="center", fontsize=9)
for a, t, y in ((ax[0], "Left lean with the SAME smell on both antennae", "Left minus right turn-cell spikes in 2 s\n(16 runs, bar = 1 standard error)"),
                (ax[1], "Smell cell CB0683, one-sided smell", "Extra spikes in 2 s (mean of 16 runs)")):
    a.set_xticks(range(4), [l for _, l in names], fontsize=9); a.set_title(t, fontsize=12); a.set_ylabel(y)
    a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", color="#ddd", linewidth=0.6); a.set_axisbelow(True)
ax[0].set_ylim(0, 7); ax[1].legend(frameon=False, loc="upper right"); ax[1].set_ylim(0, 85)
fig.suptitle("Making the weaker right DP1m smell receptors fire like the left ones does NOT remove the left lean\n"
             "(a small contribution is not excluded; it narrows the smell cell's one-sided gap).", fontsize=12, y=1.03)
fig.tight_layout(); fig.savefig("docs/results/2026-12-06-dp1m-balance.png", dpi=130, bbox_inches="tight")
