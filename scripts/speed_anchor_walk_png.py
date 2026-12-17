"""Owner picture: walking food test after the Roadrunner speed anchor (2026-12-10)."""
import json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

ROOT = Path("runs/speed-anchor/results/walk")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/results/2026-12-10-speed-anchor-walking-food-test.png")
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
            xs = [0.0] + [row["position_mm"][0] for row in tr]
            ys = [0.0] + [row["position_mm"][1] for row in tr]
            ax.plot(xs, ys, color=color, lw=1.8)
            ax.plot(xs[-1], ys[-1], "o", color=color, ms=5)
        ax.add_patch(Circle(food[:2], 1.5, facecolor="#e9bd4d", edgecolor="#a07a10", zorder=3))
        ax.annotate("", xy=(5, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="black", lw=1.5))
        ax.set_xlim(-16, 34); ax.set_ylim(-20, 24); ax.set_aspect("equal")
        ax.grid(color="#eeeeee"); ax.tick_params(labelsize=9)
        if r == 0: ax.set_title(b_label, fontsize=13)
        if c == 0: ax.set_ylabel(arm_label + "\n\nmm", fontsize=13)
axes[0][3].legend(handles=[plt.Line2D([], [], color=k, lw=2) for k in COLORS],
                  labels=[f"run {i+1}" for i in range(4)], loc="lower right", fontsize=9, title="4 runs each")
fig.suptitle("Walking food test with the speed set by Roadrunner: FAIL. The fly walks, but not toward the food\n"
             "Arrow = start point and facing; yellow dot = sugar (12 mm away); 8 s per run; dot at line end = where it stopped",
             fontsize=13.5, y=0.995)
fig.text(0.5, 0.012,
         "Speed while walking 2.9 ± 0.6 mm/s (smell on; real hungry flies 6-8), up from 1.6 before the anchor.\nIt stays slow because Roadrunner stays at its resting rate (~5.6/s) while walking, not the 11.8/s used for the anchor.\n"
         "With smell on it drifts left whether the food is left or right (+19° and +18°). The right antenna's smell cells fire ~49% more than the left's wherever the food is.\n"
         "When the food is straight ahead it walks into it and the brain's feeding command is on while its mouth touches the sugar (2 of 4 runs in every row, including smell blocked).",
         ha="center", fontsize=10.5)
fig.tight_layout(rect=(0, 0.075, 1, 0.96))
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=110)
print(OUT)
