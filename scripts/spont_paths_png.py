"""Picture for the owner: walking paths with and without resting smell-receptor firing (runs/spont-closed)."""

import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "runs/spont-closed")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/results/2026-11-27-resting-smell-paths.png")
s = json.loads((ROOT / "summary.json").read_text("utf-8"))
seeds = list(s["runs"]["A"])
GREY, BLUE = "#8a8f98", "#2563eb"
ncol = 4
nrow = int(np.ceil(len(seeds) / ncol))
fig, axes = plt.subplots(nrow, ncol, figsize=(4.2 * ncol, 4.4 * nrow + 1.3), squeeze=False)


def load(folder):
    f = Path("runs") / folder
    rows = [json.loads(x) for x in (f / "trace.jsonl").open()]
    cfg = json.loads(str(np.load(f / "replay.npz")["config"]))
    m = json.loads((f / "metrics.json").read_text("utf-8"))
    eat_t = next((e["time_s"] for e in m["found_events"] if e["food"] == 0), None)
    head = np.array(
        [np.mean([r["antenna_left_mm"][:2], r["antenna_right_mm"][:2]], axis=0) for r in rows]
    )
    t = np.array([r["time_s"] for r in rows])
    return head, t, cfg, eat_t


every = np.concatenate([load(s["runs"][c][k]["folder"])[0] for c in ("A", "B") for k in seeds])
LIM = [(float(every[:, i].min()) - 1, float(every[:, i].max()) + 1) for i in (0, 1)]

for ax, seed in zip(axes.flat, seeds, strict=False):
    for cond, color, z in (("A", GREY, 2), ("B", BLUE, 3)):
        head, t, cfg, eat_t = load(s["runs"][cond][seed]["folder"])
        end = np.searchsorted(t, eat_t) + 1 if eat_t else len(t)
        ax.plot(head[:end, 0], head[:end, 1], color=color, lw=2, zorder=z)
        if eat_t:
            ax.plot(*head[end - 1], marker="*", ms=16, color=color, mec="white", zorder=z + 2)
    fx, fy = cfg["foods_mm"][0][:2]
    reach = float(cfg.get("reach_mm", 1.3))
    ax.add_patch(Circle((fx, fy), reach, color="#f59e0b", alpha=0.35, zorder=1))
    ax.plot(fx, fy, "o", color="#b45309", ms=5, zorder=1)
    ax.plot(*head[0], "o", color="black", ms=5, zorder=4)
    a_ate = s["runs"]["A"][seed]["food1_eaten"]
    b_ate = s["runs"]["B"][seed]["food1_eaten"]
    ax.set_title(
        f"第 {seed} 次   无:{'吃到' if a_ate else '没吃到'}   有:{'吃到' if b_ate else '没吃到'}",
        fontsize=11,
    )
    ax.set_aspect("equal")
    ax.set_xlim(*LIM[0])
    ax.set_ylim(*LIM[1])
    ax.grid(color="#e5e7eb", lw=0.6)
    ax.tick_params(labelsize=8)
for ax in list(axes.flat)[len(seeds) :]:
    ax.axis("off")
a = sum(s["runs"]["A"][k]["food1_eaten"] for k in seeds)
b = sum(s["runs"]["B"][k]["food1_eaten"] for k in seeds)
fig.suptitle(
    f"苍蝇走向第一个食物（俯视，单位毫米，10 秒）   吃到：无静息放电 {a}/{len(seeds)}，"
    f"有静息放电 {b}/{len(seeds)}",
    fontsize=14,
    y=0.985,
)
handles = [
    plt.Line2D([], [], color=GREY, lw=2, label="无：嗅觉感受器平时不放电（原来的做法）"),
    plt.Line2D([], [], color=BLUE, lw=2, label="有：每个嗅觉感受器平时 8 次/秒（实测值）"),
    plt.Line2D([], [], ls="", marker="*", ms=12, color="black", label="吃到的位置"),
    plt.Line2D([], [], ls="", marker="o", ms=10, color="#f59e0b", alpha=0.5, label="食物"),
    plt.Line2D([], [], ls="", marker="o", ms=5, color="black", label="起点"),
]
fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=10, frameon=False)
fig.tight_layout(rect=(0, 0.05, 1, 0.965))
fig.savefig(OUT, dpi=110)
print(OUT)
