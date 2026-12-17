"""Owner picture: walking food test with both antennae right-copied (diagnostic) (2026-12-10)."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

ROOT = Path("runs/right-copied-walk/results/walk")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/results/2026-12-10-right-copied-walking-food-test.png")
ARMS = [("active", "Smell on"), ("blind", "Smell blocked"), ("no_yaw", "Brain's turning removed")]
BEARINGS = [("left", "Food to its left"), ("right", "Food to its right"),
            ("ahead", "Food ahead"), ("behind", "Food behind")]
SEEDS = [24208, 24209, 24210, 24211]
COLORS = ["#2a6fdb", "#e07b00", "#1a9a5a", "#c8323c"]

def rows(folder):
    return [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines() if line.strip()]

fig, axes = plt.subplots(3, 4, figsize=(15, 11.6), sharex=True, sharey=True)
for r, (arm, arm_label) in enumerate(ARMS):
    for c, (bearing, b_label) in enumerate(BEARINGS):
        ax = axes[r][c]
        food = None
        for seed, color in zip(SEEDS, COLORS):
            tr = rows(ROOT / f"{arm}-{seed}-{bearing}")
            food = tr[0]["food_mm"]
            x0 = tr[0]["position_mm"][0]; xs = [x0] + [row["position_mm"][0] for row in tr]
            ys = [0.0] + [row["position_mm"][1] for row in tr]
            ax.plot(xs, ys, color=color, lw=1.8)
            ax.plot(xs[-1], ys[-1], "o", color=color, ms=5)
        ax.add_patch(Circle(food[:2], 1.5, facecolor="#e9bd4d", edgecolor="#a07a10", zorder=3))
        ax.annotate("", xy=(x0 + 5, 0), xytext=(x0, 0), arrowprops=dict(arrowstyle="->", color="black", lw=1.5))
        ax.set_xlim(-16, 34); ax.set_ylim(-20, 24); ax.set_aspect("equal")
        ax.grid(color="#eeeeee"); ax.tick_params(labelsize=9)
        if r == 0: ax.set_title(b_label, fontsize=13)
        if c == 0: ax.set_ylabel(arm_label + "\n\nmm", fontsize=13)
axes[0][3].legend(handles=[plt.Line2D([], [], color=k, lw=2) for k in COLORS],
                  labels=[f"run {i+1}" for i in range(4)], loc="lower right", fontsize=9, title="4 runs each")
fig.suptitle("Walking food test with both antennae given copies of the right antenna's smell cells: failed the turn-toward-food rule, as before\n"
             "Arrow = start point and facing; yellow dot = sugar (12 mm away); 8 s per run; dot at line end = position at 8 s",
             fontsize=13.5, y=0.995)
fig.text(0.5, 0.012,
         "Smell input is now even: smell-cell spikes per run 95,099 left vs 95,045 right (food left; before the copy the right fired ~49% more). Walking speed 3.15 ± 0.32 mm/s (before 3.55 ± 0.83; real hungry flies 6-8).\n"
         "Net turn at 8 s with smell on: food left +16° ± 26, food right +7° ± 29 (positive = left). Individually 3 of 4 food-left runs ended turned left and 3 of 4 food-right runs\n"
         "ended turned right, but mostly by a few degrees, with one large opposite turn each; 4 runs per side is too few to call that steering. Smell blocked: +56° ± 39.\n"
         "At 1 s every smell-on left/right run had turned left (+12° to +26°); smell blocked, 2 of 8. Food ahead: mouth on sugar with feeding command 0 of 4 (before the copy 2 of 4).",
         ha="center", fontsize=10)
fig.tight_layout(rect=(0, 0.075, 1, 0.96))
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=110)
print(OUT)
