"""Picture for docs/tracks/sensor-side-PLAN.md from runs/sensor-side/summary.json."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
s = json.load(open("runs/sensor-side/summary.json"))
bars = [("R0", "as is"), ("R2", "LEFT idle\nhumidity/heat\nsensors off"), ("R1", "RIGHT idle\nhumidity/heat\nsensors off"),
        ("R3", "BOTH sides'\nhumidity/heat\nsensors off"), ("R4", "all idle\nsense cells off\n(repeat of earlier\nfinding, new runs)")]
fig, ax = plt.subplots(figsize=(11, 5.4))
for i, (k, name) in enumerate(bars):
    v, se = s[k]["lean"]
    ax.bar(i, v, 0.6, yerr=se, capsize=4, color="#9aa4ad" if k == "R0" else "#2a78c2", edgecolor="white", linewidth=2)
    ax.text(i, v + se + 0.25, f"{v:+.1f}", ha="center", fontsize=11)
ax.set_xticks(range(len(bars)), [b[1] for b in bars], fontsize=10)
ax.axhline(0, color="#333", linewidth=0.8); ax.set_ylim(-1.5, 7.5)
ax.set_ylabel("Left lean with EQUAL smell on both antennae\n(left minus right turn cell, spikes in 2 s;\n16 new runs each, bar = 1 standard error)  above 0 = turns LEFT")
ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#ddd", linewidth=0.6); ax.set_axisbelow(True)
ax.set_title("Fly held still, stronger smell. Turning off either side's idle sensors alone doesn't clearly remove the left lean\n"
             "(the two sides don't differ beyond the noise); turning off both sides removes it, like turning off every idle sense cell.", fontsize=12)
fig.tight_layout(); fig.savefig("docs/results/2026-12-06-sensor-side.png", dpi=130, bbox_inches="tight")
