"""Picture for docs/tracks/lean-symmetry-PLAN.md (numbers from runs/outside-audit, reviewed)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
panels = [("Stronger smell (16 new runs)", [("as is", 4.75, 0.70), ("idle humidity/heat\nsensors silenced", -1.00, 1.01)]),
          ("Weaker smell (8 runs, first look)", [("as is", 3.12, 0.72), ("idle humidity/heat\nsensors silenced", 3.38, 0.84),
                                                 ("left/right wiring\nevened out", -0.50, 0.42)])]
fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True, gridspec_kw={"width_ratios": [2, 3]})
for ax, (title, bars) in zip(axes, panels):
    for i, (name, v, se) in enumerate(bars):
        ax.bar(i, v, 0.6, yerr=se, capsize=4, color="#9aa4ad" if i == 0 else "#2a78c2", edgecolor="white", linewidth=2)
        ax.text(i, v + (se + 0.25 if v >= 0 else -se - 0.6), f"{v:+.1f}", ha="center", fontsize=11)
    ax.set_xticks(range(len(bars)), [b[0] for b in bars], fontsize=10)
    ax.axhline(0, color="#333", linewidth=0.8); ax.set_title(title, fontsize=12)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#ddd", linewidth=0.6); ax.set_axisbelow(True)
axes[0].set_ylabel("Left lean with EQUAL smell on both antennae\n(left minus right turn cell, spikes in 2 s; bar = 1 standard error)\nabove 0 = turns LEFT")
axes[0].set_ylim(-3, 7)
fig.suptitle("Fly held still. Silencing humidity/heat sensors that fire with nothing to sense removes the left lean at the stronger smell,\n"
             "but not at the weaker one; there only evening out the left/right wiring removed it (mostly by weakening the left response).", fontsize=12)
fig.tight_layout(); fig.savefig("docs/results/2026-12-06-outside-audit-left-lean.png", dpi=130, bbox_inches="tight")
