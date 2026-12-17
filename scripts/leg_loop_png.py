"""Picture for the walking leg-sensing test (docs/tracks/leg-loop-PLAN.md Result)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

d = json.load(open("runs/leg-loop/results/score.json"))
G = d["groups"]
def both(arm):
    v = [np.mean(G[f"{arm}-{b}"][f"DNa02_{s}_walking_hz"]["values"]) for b in ("left","right","ahead","behind") for s in ("left","right")]
    return float(np.mean(v)), float(np.std(v))

fig, axes = plt.subplots(1, 3, figsize=(15, 5.2), dpi=130)
ink, muted = "#1f2328", "#6e7781"
# Panel 1: turn cells
ax = axes[0]
labels = ["Real fly\nwalking", "Still fly,\nlegs replayed\nat full speed", "Walking test,\nlegs felt", "Walking test,\nlegs not felt"]
vals = [19.9, 29.25, both("legs_on_active")[0], both("legs_off_active")[0]]
cols = ["#9aa4ad", "#2f6fbf", "#2f6fbf", "#c8cdd2"]
b = ax.bar(labels, vals, color=cols, width=0.6)
for r, v in zip(b, vals):
    ax.text(r.get_x()+r.get_width()/2, v+0.6, f"{v:.1f}", ha="center", color=ink, fontsize=11)
ax.set_ylabel("Turn-cell firing while walking,\nboth sides averaged (spikes/s)", color=ink)
ax.set_title("1. Turn cells stay nearly silent\nin the walking test", loc="left", color=ink, fontsize=12)
ax.set_ylim(0, 34)
# Panel 2: walking command and speed
ax = axes[1]
labels = ["Captured walk\n(full command)", "Brain's own command,\nwalking test"]
speed = [14.6, 1.6]
b = ax.bar(labels, speed, color=["#2f6fbf", "#d08a2e"], width=0.5, zorder=2)
for r, v, t in zip(b, speed, ["14.6 mm/s", "1.6 mm/s\n(and walking only\n3.1-3.5 of 8 s)"]):
    ax.text(r.get_x()+r.get_width()/2, v+0.3, t, ha="center", color=ink, fontsize=11)
ax.axhspan(6, 12, color="#2e9d5b", alpha=0.12, zorder=0)
ax.text(0.55, 9, "real hungry flies\n6-12 mm/s", color="#2e7d4b", fontsize=9.5, va="center", ha="center")
ax.set_ylabel("Walking speed (mm per second)", color=ink)
ax.set_title("2. With the brain in charge,\nthe fly creeps", loc="left", color=ink, fontsize=12)
ax.set_ylim(0, 18)
# Panel 3: front-foot touchdowns
ax = axes[2]
labels = ["Full command\n(per 3 s)", "Walking test\n(per 8 s)"]
td = [34, 1]
b = ax.bar(labels, td, color=["#2f6fbf", "#d08a2e"], width=0.5)
for r, v, t in zip(b, td, ["~34 steps", "1 per foot\n(the landing at the\nstart; afterwards\nfeet never lift\nlong enough)"]):
    ax.text(r.get_x()+r.get_width()/2, v+0.8, t, ha="center", color=ink, fontsize=11)
ax.set_ylabel("Front-foot touchdowns felt", color=ink)
ax.set_title("3. Front feet stay down, so touch\nsensing gets almost no input", loc="left", color=ink, fontsize=12)
ax.set_ylim(0, 45)
for ax in axes:
    for s in ("top","right"): ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(muted); ax.spines["bottom"].set_color(muted)
    ax.tick_params(colors=ink, labelsize=9.5)
    ax.yaxis.grid(True, color="#e6e8eb"); ax.set_axisbelow(True)
fig.suptitle("Walking test with leg sensing: failed. Food left/right/ahead/behind, 4 seeds each, 48 runs, 8 s",
             x=0.01, ha="left", color=ink, fontsize=13, fontweight="bold")
fig.text(0.01, 0.005, "Fly did not turn toward food (left +3.9 deg, right +7.9 deg: same direction both times). Foot-contact reading matched the physics in every window checked. "
         "Weak walking command is a plausible reason, not proven.", color=muted, fontsize=9.5)
fig.tight_layout(rect=(0, 0.04, 1, 0.94))
fig.savefig("docs/results/2026-12-10-walking-leg-sense-test.png")
