"""Owner picture: fitted rate brain, held-still one-antenna smell test (v1 vs v2), plus v2 fit quality.
docs/tracks/rate-fit-PLAN.md and rate-fit-v2-PLAN.md."""
import json
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt

V = {"Fit 1: smell relay only": (Path("runs/rate-fit/results"), range(0, 5)),
     "Fit 2: + smell-reflex and learning areas": (Path("runs/rate-fit/results_v2"), range(10, 15))}
SAME, OTHER, INK, MUTED = "#2a6fdb", "#e07b39", "#222222", "#777777"
fig = plt.figure(figsize=(12.5, 7.6))
gs = fig.add_gridspec(2, 3, height_ratios=[1, 0.45], hspace=0.45, wspace=0.35)
ymax = 16
for col, (name, (R, seeds)) in enumerate(V.items()):
    ax = fig.add_subplot(gs[0, col])
    same, other = [], []
    for s in seeds:
        v = json.load(open(R / f"seed{s}.json"))["verdict"]["30"]
        same += [v["dLEFT"]["left"], v["dRIGHT"]["right"]]; other += [v["dLEFT"]["right"], v["dRIGHT"]["left"]]
    x = np.arange(len(same))
    ax.bar(x - 0.2, same, 0.38, color=SAME, label="turn cell on the smell side")
    ax.bar(x + 0.2, other, 0.38, color=OTHER, label="turn cell on the other side")
    ax.axhline(3, color=INK, lw=1, ls="--"); ax.text(len(same) - 0.5, 3.3, "pass: smell side +3 and 3 above the other side", ha="right", fontsize=8, color=INK)
    ax.axhline(14, color=MUTED, lw=1, ls=":"); ax.text(len(same) - 0.5, 14.3, "real fly ~+14 (still, 500 ms pulse)", ha="right", fontsize=8, color=MUTED)
    ax.axhline(0, color=INK, lw=0.6)
    ax.set_xticks(x); ax.set_xticklabels([f"fit {i // 2 + 1}\n{'L' if i % 2 == 0 else 'R'}" for i in x], fontsize=7)
    ax.set_ylim(-4, ymax); ax.set_ylabel("change in firing (spikes/s)")
    npass = sum(json.load(open(R / f"seed{s}.json"))["verdict"]["30"]["pass"] for s in seeds)
    ax.set_title(f"{name}\npassed {npass} of 5 fits (need 4)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    if col == 0: ax.legend(fontsize=8, loc="center left", frameon=False)
# v2 fit quality: model vs recorded, downstream targets
ax = fig.add_subplot(gs[0, 2])
R, seeds = V["Fit 2: + smell-reflex and learning areas"]
xs, ys, cs = [], [], []
for s in seeds:
    f = json.load(open(R / f"seed{s}.json"))["fit"]
    for k, v in f["lh"].items():
        for key in ("dE2hex", "dGerAc"):
            xs.append(v[key][1]); ys.append(v[key][0]); cs.append("#6a8caf")
    for k, v in f["mbon"].items():
        xs.append(v["odor"][1] - v["rest"][1]); ys.append(v["odor"][0] - v["rest"][0]); cs.append("#2f6b3a")
ax.scatter(xs, ys, s=12, c=cs, alpha=0.7)
lim = max(max(xs), max(ys)) * 1.05; ax.plot([0, lim], [0, lim], color=MUTED, lw=1)
ax.set_xlabel("recorded odor response (spikes/s)"); ax.set_ylabel("model (spikes/s)")
ax.set_title("Fit 2 match to recordings\nblue: smell-reflex cells, green: learning-area output", fontsize=10)
ax.spines[["top", "right"]].set_visible(False)
# text panel
ax = fig.add_subplot(gs[1, :]); ax.axis("off")
sc1 = json.load(open("runs/rate-fit/results/score.json")); sc2 = json.load(open("runs/rate-fit/results_v2/score.json"))
def ms(sc, k): m, s = sc["mean_sd"][k]; return f"{m:+.2f} ± {s:.2f}"
lines = [
    "Bars: change in the two turn cells (DNa02). L = smell on the left antenna, R = on the right; fly held still; every smell cell on that antenna +30 spikes/s. Each fit = an independent optimizer run.",
    f"Fit 1 average: smell left -> left cell {ms(sc1, 'A30 dLEFT DNa02 left')}, right cell {ms(sc1, 'A30 dLEFT DNa02 right')}.   "
    f"Fit 2 average: left cell {ms(sc2, 'A30 dLEFT DNa02 left')}, right cell {ms(sc2, 'A30 dLEFT DNa02 right')}  (spikes/s, mean ± sd over 5 fits).",
    "Real fly (Rayshubskiy 2025, held out, never used for fitting; light on one antenna, 500 ms, 4 flies): smell-side turn cell about +14, other side about +3 on average.",
    "Fit 2 was designed after seeing Fit 1's result, so it is not a blind test. Not shown: timing, walking, finding food.",
]
for i, t in enumerate(lines):
    ax.text(0, 0.85 - i * 0.25, t, fontsize=9.5, color=INK, transform=ax.transAxes)
fig.suptitle("Fitted brain model: does smell on one side drive the same-side turn cell?", fontsize=13, x=0.01, ha="left")
out = Path("docs/results/2026-12-11-fitted-brain-side-test.png"); fig.savefig(out, dpi=110, bbox_inches="tight"); print(out)
