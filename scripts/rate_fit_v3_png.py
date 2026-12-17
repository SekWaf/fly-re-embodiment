"""Owner picture: v3 fitted brain, never-seen vinegar, one side stronger (docs/tracks/rate-fit-v3-PLAN.md)."""
import json
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = Path("runs/rate-fit/results_v3"); S = range(20, 25)
v = [json.load(open(R / f"seed{s}.json"))["verdict"] for s in S]; sw = json.load(open(R / "h1_sweep.json"))
L, E, RR, INK, MUT = "#2a6fdb", "#9a9a9a", "#e07b39", "#222222", "#666666"
fig, (a, b) = plt.subplots(1, 2, figsize=(13, 6.4), gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.25})
x = np.arange(5)
for off, key, c, lab in ((-0.27, "L strong", L, "left antenna gets 2x the smell"), (0, "EQUAL", E, "both antennae equal"), (0.27, "R strong", RR, "right antenna gets 2x the smell")):
    y = [k[f"{key}: left minus right"] for k in v]; a.bar(x + off, y, 0.25, color=c, label=lab)
    for xi, yi in zip(x + off, y): a.text(xi, yi + (0.15 if yi > 0 else -0.15), f"{yi:+.1f}", ha="center", va="bottom" if yi > 0 else "top", fontsize=8.5, color=INK)
for yy in (3, -3): a.axhline(yy, color=INK, lw=1, ls="--")
a.axhline(0, color=INK, lw=0.8); a.set_xlim(-0.6, 5.5); a.text(4.55, 3.1, "blue must\nreach +3", va="bottom", fontsize=8.5); a.text(4.55, -3.1, "orange must\nreach -3", va="top", fontsize=8.5)
a.set_xticks(x); a.set_xticklabels([f"fit {i+1}\n{'pass' if k['pass'] else 'FAIL'}" for i, k in enumerate(v)]); a.set_ylim(-6, 10.5)
a.set_ylabel("turn-cell lean (left minus right, spikes/s)\nright  <          >  left"); a.legend(frameon=False, fontsize=9, loc="upper left")
a.set_title("Vinegar, twice as strong on one side: 3 of 5 fits pass, 4 needed", fontsize=11, loc="left")
d = np.array(sw["d"]) * 100
b.axvspan(0.29, 3.93, color="#ecd9a8", zorder=0); b.text(8, -4.6, "yellow strip: average difference in our\nwalking runs, 0.3-4%\n(single moments reach 80%)", va="center", fontsize=9, color=MUT)
for i, s in enumerate(S): b.plot(d, sw["results_v3"][str(s)], color=L, lw=2, alpha=0.75, label="the 5 fitted brains" if i == 0 else None)
for i, s in enumerate(range(10, 15)): b.plot(d, sw["results_v2"][str(s)], color=E, lw=1.5, label="earlier brains, link not fitted" if i == 0 else None)
b.axhline(0, color=INK, lw=0.8); b.axvline(0, color=INK, lw=0.5); b.set_ylim(-6, 10.5)
b.set_xlabel("more smell on the right  <   difference (%)   >  more smell on the left"); b.legend(frameon=False, fontsize=9, loc="upper left")
b.set_title("Smaller differences (observation, not a test)", fontsize=11, loc="left")
for ax in (a, b): ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("Fitted brain, fly held still: does it lean toward the side with more vinegar?", fontsize=14, x=0.06, ha="left", y=0.98)
fig.text(0.06, -0.03, "The brain was fitted to recordings of smell on ONE antenna; it never saw vinegar, or both antennae at unequal strength. Every fit leans toward the stronger side at 2x, \n"
         "but equal smell still tips it left. "
         "Zero = same lean as with no smell. Not shown: walking, wind, finding food.", fontsize=9.5, color=INK, va="top")
out = Path("docs/results/2026-12-12-fitted-brain-vinegar-sides.png"); fig.savefig(out, dpi=110, bbox_inches="tight"); print(out)
