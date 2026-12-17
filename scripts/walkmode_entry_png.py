"""Picture for docs/tracks/walkmode-entry-PLAN.md."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

s = json.load(open("runs/walkmode-entry/score.json"))
fig, axes = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw={"width_ratios": [1.25, 1]})
ax = axes[0]
items = [("left antenna wind\n(as traced)", "E_left|as_is", "#e08a2c"),
         ("left antenna wind,\nleft-to-right link\nweakened", "E_left|cut_L", "#f2c08f"),
         ("right antenna wind\n(mirrored copy)", "E_right|as_is", "#2a78c2"),
         ("right antenna wind,\nright-to-left link\nstrengthened", "E_right|boost_R", "#8fbce6")]
for i, (lab, k, c) in enumerate(items):
    v = s["shift"][k]
    ax.bar(i, v["mean"], 0.6, yerr=v["sd"], capsize=4, color=c)
    elig = 12 - s["loop_on_at_wind_off_for_arm"][k]
    ax.text(i, -54, f"wind switched loop on:\n{s['loop_on_seeds'][k]} of {elig} runs*\n{v['pos']} turn left, {v['neg']} right", ha="center",
            fontsize=8.5, color="#444")
ax.axhline(0, color="#666", lw=0.8)
ax.set_xticks(range(len(items)), [x[0] for x in items], fontsize=9)
ax.set_ylim(-62, 30)
ax.text(1.5, -61, "* runs where the loop was already on with no wind are left out", ha="center", fontsize=8, color="#666")
ax.grid(axis="y", color="#e8e8e8")
ax.set_ylabel("turn caused by wind, deg/s (+ = left, - = right)\nbar = mean and spread, 12 runs")
ax.set_title("One link across the midline switches the loop on or off", fontsize=10.5)
ax = axes[1]
arms = [("no wind", "off|as_is"), ("left antenna\nwind", "E_left|as_is"), ("right antenna wind,\nlink strengthened", "E_right|boost_R")]
x = np.arange(len(arms))
for side, col, off in (("PS059_L", "#e08a2c", -0.2), ("PS059_R", "#2a78c2", 0.2)):
    ax.bar(x + off, [s["PS059"][a][side] for _, a in arms], 0.38, color=col,
           label=f"{'left' if side.endswith('L') else 'right'} brake cells (PS059)")
ax.set_xticks(x, [a[0] for a in arms], fontsize=9)
ax.set_ylabel("brake-cell spikes in 4 s (2 cells per side, mean of 12 runs)")
ax.legend(fontsize=8.5, loc="upper left")
ax.grid(axis="y", color="#e8e8e8")
ax.set_title("The left brake cells already fire twice as much at rest", fontsize=10.5)
fig.suptitle("Held still, turn cells at walking rate, food smell. Weakening one left-to-right link removes the left antenna's wind turn;\n"
             "strengthening its right-to-left twin switches the mirror loop on, but the brain still does not turn; the left brake cells start about twice as high (cause untested). Exploratory.",
             fontsize=11)
fig.tight_layout()
fig.savefig("docs/results/2026-12-08-wind-crossing-link.png", dpi=120, bbox_inches="tight")
print("ok")
