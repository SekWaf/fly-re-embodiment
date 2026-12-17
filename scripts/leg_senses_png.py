"""Picture of the held-still leg-sense replay test (docs/tracks/leg-senses-PLAN.md).
Data: runs/leg-senses/score.json. Out: docs/results/2026-12-08-leg-senses-turn-cells.png
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = json.load(open("runs/leg-senses/score.json"))
arms = [("off", "legs not felt"), ("stand", "legs standing"), ("straight", "both sides walking"),
        ("straight_hook_claw_club", "walking: joint\nsensors only"), ("straight_touch", "walking: touch\nonly"),
        ("left_only", "left legs walking,\nright standing"), ("right_only", "right legs walking,\nleft standing")]
L, R, Ls, Rs, Y, Ys = [], [], [], [], [], []
for a, _ in arms:
    bs = d["arms"][a]["by_side"]
    L.append(bs["left"]["DNa02_hz"]["mean"]); Ls.append(bs["left"]["DNa02_hz"]["sd"])
    R.append(bs["right"]["DNa02_hz"]["mean"]); Rs.append(bs["right"]["DNa02_hz"]["sd"])
    y = d["arms"][a]["decoder_yaw_deg_s_positive_left"]; Y.append(y["mean"]); Ys.append(y["sd"])

fig, (ax, ay) = plt.subplots(2, 1, figsize=(12, 8.2), dpi=130, gridspec_kw={"height_ratios": [3, 2]})
x = range(len(arms)); w = 0.38
ax.bar([i - w / 2 for i in x], L, w, yerr=Ls, color="#2a78c4", edgecolor="white", label="left turn cell", capsize=3)
ax.bar([i + w / 2 for i in x], R, w, yerr=Rs, color="#e08a2c", edgecolor="white", label="right turn cell", capsize=3)
ax.axhspan(6.14, 26.25, color="#2e9e5b", alpha=0.10, lw=0, zorder=0)
ax.axhline(19.91, color="#2e9e5b", lw=1.5, ls="--", zorder=0)
ax.text(-0.45, 20.6, "real walking fly: median 20/s\n(shaded: range 6-26, 5 cells)", color="#2e9e5b", fontsize=8.5, ha="left", va="bottom")
ax.axhline(1.29, color="#777", lw=1, ls=":")
ax.text(-0.45, 2.0, "real fly standing still: 1.3/s", color="#666", fontsize=8.5, ha="left")
ax.set_ylabel("turn cell (DNa02) firing, spikes/s")
ax.set_xticks(list(x)); ax.set_xticklabels([n for _, n in arms], fontsize=9)
ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=9)
ax.set_title("Feeding the legs' own sensors into the brain (fly held still, leg movements replayed, no smell, no wind, no hand-set push)",
             fontsize=10.5, loc="left")
cols = ["#2a78c4" if v > 0 else "#e08a2c" for v in Y]
ay.bar(list(x), Y, 0.55, yerr=Ys, color=cols, edgecolor="white", capsize=3)
ay.axhline(0, color="#333", lw=0.8)
ay.set_ylabel("turn the brain orders, deg/s\n(+ left, - right)")
ay.set_xticks(list(x)); ay.set_xticklabels([n for _, n in arms], fontsize=9)
ay.spines[["top", "right"]].set_visible(False)
fig.text(0.01, 0.01,
         "12 runs per bar (mean, line = spread between runs), 3 s each. Exploratory test, planned and reviewed before running. "
         "\nThe touch input is the least certain (sensor location on the leg unverified; its strength borrowed from one measured bristle).\n"
         "The left/right mirror check could not be scored by the pre-set rule (a sensor gate failed); left vs right shown as observed.",
         fontsize=8.3, color="#444")
plt.tight_layout(rect=(0, 0.07, 1, 1))
plt.savefig("docs/results/2026-12-08-leg-senses-turn-cells.png")
print("ok")
