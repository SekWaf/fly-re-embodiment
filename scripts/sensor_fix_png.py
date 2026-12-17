"""Picture for Amendment 1 of docs/tracks/sensor-side-PLAN.md from runs/sensor-fix/summary.json."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

s = json.load(open("runs/sensor-fix/summary.json"))
bars = [("R0 old default", "before the change", "#9aa4ad"),
        ("R3 sensors silenced", "humidity/heat sensors\nswitched off by hand\n(earlier test)", "#7fa7cf"),
        ("N0 new default", "AFTER the change\n(new default)", "#2a78c2")]
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [3, 1.7]})
for i, (k, name, c) in enumerate(bars):
    v, se = s[k]["lean"]
    hz = s[k]["sensor_hz_none"]
    ax.bar(i, v, 0.6, yerr=se, capsize=4, color=c, edgecolor="white", linewidth=2)
    ax.text(i, v + se + 0.25, f"{v:+.1f}", ha="center", fontsize=12)
    ax.text(i, -1.6, f"idle humidity/heat sensors:\n{hz['left']:.0f} Hz left, {hz['right']:.0f} Hz right",
            ha="center", fontsize=9, color="#444")
ax.set_xticks(range(len(bars)), [b[1] for b in bars], fontsize=10)
ax.set_title("Stronger smell", fontsize=12)
w = s["N1 new default, weak smell (descriptive)"]["lean"]
# before-change weak-smell lean from docs/tracks/lean-symmetry-PLAN.md arm 19 (other seeds 49-56, n=8)
for j, (v, se, c) in enumerate([(3.12, 0.72, "#9aa4ad"), (w[0], w[1], "#2a78c2")]):
    bx.bar(j, v, 0.6, yerr=se, capsize=4, color=c, edgecolor="white", linewidth=2)
    bx.text(j, v + se + 0.25, f"{v:+.1f}", ha="center", fontsize=12)
bx.set_xticks([0, 1], ["before\n(earlier test,\nother 8 runs)", "AFTER the\nchange"], fontsize=10)
bx.set_title("Weaker smell: still leans left\n(not expected to change)", fontsize=12)
for a in (ax, bx):
    a.axhline(0, color="#333", linewidth=0.8); a.set_ylim(-2.0, 7.5)
    a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", color="#ddd", linewidth=0.6); a.set_axisbelow(True)
ax.set_ylabel("Left lean with EQUAL smell on both antennae\n(left minus right turn cell, spikes in 2 s;\n16 runs each unless marked, bar = 1 standard error)  above 0 = turns LEFT")
fig.suptitle("Fly held still. After the change, the model's humidity/heat sensors are quiet at rest and the strong-smell left lean is gone,\n"
             "the same as switching them off by hand. The weak-smell left lean remains (a separate, still-open cause).", fontsize=12)
fig.tight_layout(); fig.savefig("docs/results/2026-12-07-sensor-fix.png", dpi=130, bbox_inches="tight")
