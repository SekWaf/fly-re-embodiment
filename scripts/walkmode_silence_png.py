"""Picture for docs/tracks/walkmode-silence-PLAN.md."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

s = json.load(open("runs/walkmode-silence/score.json"))
fig, axes = plt.subplots(1, 2, figsize=(14, 5.4), gridspec_kw={"width_ratios": [1.5, 1]})
ax = axes[0]
items = [("nothing\nswitched off", "none"), ("AMMC003\n(one cell)", "AMMC003_521009"), ("DNb06\nleft", "DNb06_L"),
         ("DNp21\nleft", "DNp21_L"), ("DNg29\nleft", "DNg29_L"), ("back-up cells\n(MDN, DNpe023)", "MDN_DNpe023"),
         ("PS059\nleft", "PS059_L")]
for i, (lab, k) in enumerate(items):
    v = s["T"][k]
    c = "#c0392b" if k == "PS059_L" else ("#555" if k == "none" else "#9aa4ad")
    ax.bar(i, v["mean"], 0.6, yerr=v["sd"], capsize=4, color=c)
    ax.text(i, -62, f"{v['pos']}/12 left\n{v['neg']}/12 right", ha="center", fontsize=8, color="#444")
ax.axhline(0, color="#666", lw=0.8)
ax.set_xticks(range(len(items)), [i[0] for i in items], fontsize=9)
ax.set_ylim(-70, 130); ax.grid(axis="y", color="#e8e8e8")
ax.set_ylabel("turn caused by left-antenna wind, deg/s\n(+ = left, - = right; mean and spread, 12 runs)")
ax.set_title("Which left-side cells does the wind turn need? (each switched off in turn)", fontsize=10.5)
ax = axes[1]
arms = [("no wind", "off|none"), ("wind", "E_left|none"), ("no wind,\nPS059 off", "off|PS059_L"), ("wind,\nPS059 off", "E_left|PS059_L")]
for j, (side, col, off) in enumerate((("L", "#2a78c2", -0.2), ("R", "#e08a2c", 0.2))):
    ax.bar(np.arange(4) + off, [s["DNa02_hz"][a][side] for _, a in arms], 0.38, color=col,
           label=f"{'left' if side == 'L' else 'right'} turn cell", zorder=2)
ax.axhspan(6, 26, color="#2ecc71", alpha=0.1, label="real walking fly (6-26)", zorder=0)
ax.set_xticks(range(4), [a[0] for a in arms], fontsize=9)
ax.set_ylabel("turn-cell firing (Hz)"); ax.legend(fontsize=8.5, loc="upper left"); ax.grid(axis="y", color="#e8e8e8")
ax.set_title("With PS059 off, left-antenna wind drives the left turn cell up", fontsize=10.5)
fig.suptitle("Held still, turn cells at walking rate, food smell. Left-antenna wind lowers the left turn cell and the brain turns right; with the\n"
             "two left PS059 cells switched off, the same wind raises that cell and the turn flips left (12 of 12 runs). Other candidates: no detectable change. Exploratory.", fontsize=11)
fig.tight_layout()
fig.savefig("docs/results/2026-12-08-wind-turn-silencing.png", dpi=120, bbox_inches="tight")
print("ok")
