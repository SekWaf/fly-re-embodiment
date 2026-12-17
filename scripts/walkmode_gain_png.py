"""Picture for docs/tracks/walkmode-gain-PLAN.md."""
import json
import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

s = json.load(open("runs/walkmode-gain/score.json"))
fig, axes = plt.subplots(1, 3, figsize=(16, 5.2), gridspec_kw={"width_ratios": [1.2, 1, 1]})
# panel 1: turn-cell firing per arm (sum of both cells), standard arms
ax = axes[0]
gains = ["5", "15", "40"]
cols = {"left": "#2a78c2", "right": "#e08a2c", "front": "#7a7a7a"}
off = sum(s["DNa02_hz"]["off/0"].values()) / 2
for k, d in enumerate(("left", "right", "front")):
    v = [sum(s["DNa02_hz"][f"{d}/{g}"].values()) / 2 for g in gains]
    ax.plot([5, 15, 40], v, "o-", color=cols[d], label=f"wind from the {d}", lw=2)
ax.axhline(off, color="black", ls=":", lw=1); ax.text(40, off + 0.5, "no wind", ha="right", fontsize=9)
ax.axhspan(6, 26, color="#2ecc71", alpha=0.1, label="real walking fly (6-26)")
ax.set_xscale("log"); ax.set_xticks([5, 15, 40], ["5", "15", "40"]); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_xlabel("wind strength (spikes per second per wind cell)"); ax.set_ylabel("turn-cell firing, mean of both cells (Hz)")
ax.set_title("Stronger wind brakes the turn cells more", fontsize=11); ax.legend(fontsize=8.5); ax.set_ylim(0, 22)
ax.grid(color="#e8e8e8")
# panel 2: brake and MDN, standard vs matched at 15
ax = axes[1]
lab = ["left wind\nas is", "right wind\nas is", "left wind\nantennae\nmatched", "right wind\nantennae\nmatched"]
keys = ["left/15", "right/15", "left/15/m", "right/15/m"]
b = [s["brake"][k]["mean"] * 100 for k in keys]; e = [s["brake"][k]["sd"] * 100 for k in keys]
ax.bar(range(4), b, 0.6, yerr=e, capsize=4, color=["#2a78c2", "#e08a2c", "#8fbce6", "#f2c08f"])
for i, k in enumerate(keys):
    ax.text(i, -12, f"back-up cells\n{s['MDN_hz_per_cell'][k]:.0f} Hz", ha="center", fontsize=8.5, color="#444")
ax.set_xticks(range(4), lab, fontsize=9); ax.set_ylim(-20, 100)
ax.set_ylabel("turn-cell firing removed by wind (%)"); ax.axhline(0, color="#666", lw=0.8)
ax.set_title("Wind strength 15: most of the one-sided brake goes\naway when both antennae get equal wind input", fontsize=11)
ax.grid(axis="y", color="#e8e8e8")
# panel 3: absolute yaw, matched vs standard
ax = axes[2]
yo = s["yaw"]["off/0"]["mean"]
items = [("no wind", "off/0"), ("left wind\nas is", "left/15"), ("right wind\nas is", "right/15"),
         ("left wind\nmatched", "left/15/m"), ("right wind\nmatched", "right/15/m")]
for i, (l, k) in enumerate(items):
    y = s["yaw"][k]
    c = "#999" if k == "off/0" else ("#2a78c2" if k.startswith("left") else "#e08a2c")
    ax.bar(i, y["mean"], 0.6, yerr=y["sd"], capsize=4, color=c, alpha=1 if "/m" in k or k == "off/0" else 0.55)
ax.axhline(0, color="#666", lw=0.8)
ax.set_xticks(range(5), [i[0] for i in items], fontsize=9)
ax.set_ylabel("decoded turn, deg/s (+ = left, - = right)")
ax.set_title("Turn: every wind lowers the brain's left lean; only the\ndifference between left and right wind is informative", fontsize=11)
ax.grid(axis="y", color="#e8e8e8")
fig.suptitle("Held still, turn cells at walking rate, food smell, 8 seeds. The male map's left antenna has more wind cells. Evening out "
             "their input (test only, not adopted)\nremoves most of the one-sided brake; the left-vs-right wind difference grows "
             f"from {s['H']['15']['mean']:.0f} to {s['H']['15/m']['mean']:.0f} deg/s (positive in every seed). Still below the 20 deg/s steering bar; not a pass.",
             fontsize=11.5)
fig.tight_layout()
fig.savefig("docs/results/2026-12-08-wind-gain-matched.png", dpi=120, bbox_inches="tight")
print("ok")
