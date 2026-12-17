"""Picture for the Roadrunner resting-firing test (docs/tracks/rrn-rest-PLAN.md Result)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.load(open("runs/rrn-rest/results/score.json"))["dose_descriptive"]
x = [0, 2, 6, 10]
ink, muted = "#1f2328", "#6e7781"
fig, ax = plt.subplots(figsize=(9.5, 5.6), dpi=130)
for key, label, col in (("none", "no smell", "#2f6fbf"), ("both", "food smell on both antennae", "#d08a2e")):
    m = [d[key]["by_hz"][str(h)]["mean"] for h in x]
    sd = [d[key]["by_hz"][str(h)]["sample_sd"] for h in x]
    ax.errorbar(x, m, yerr=sd, color=col, lw=2, marker="o", ms=8, capsize=4, label=label)
    ax.text(10.3, m[-1], label, color=ink, va="center", fontsize=10.5)
ax.axvline(6, color=muted, ls=":", lw=1)
ax.text(6.1, 8.6, "measured resting rate\nof Roadrunner (~6/s)", color=muted, fontsize=9.5, va="top")
ax.set_xlabel("Roadrunner resting firing given (spikes per second)", color=ink)
ax.set_ylabel("Brain's walking-command cells (spikes per second,\naverage of 4 cells, fly held still)", color=ink)
ax.set_xticks(x); ax.set_xlim(-0.5, 14.5); ax.set_ylim(0, 9)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.yaxis.grid(True, color="#e6e8eb"); ax.set_axisbelow(True)
ax.legend(loc="upper left", frameon=False)
fig.suptitle("Roadrunner's measured resting firing wakes the walking command,\nbut then smell no longer adds to it",
             x=0.01, ha="left", color=ink, fontsize=12.5, fontweight="bold")
fig.text(0.01, 0.01, "Held still, no body. 8 seeds per point, bars = spread (SD). Test failed its pre-set rule: "
         "with resting firing on, smell gave no reliable increase.", color=muted, fontsize=9)
fig.tight_layout(rect=(0, 0.04, 1, 0.90))
fig.savefig("docs/results/2026-12-10-roadrunner-resting-firing.png")
