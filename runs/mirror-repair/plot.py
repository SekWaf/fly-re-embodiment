import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for ax, arm, title in zip(axes, ["source", "repair"], ["男性连接组原样 (as published)", "修补后 (mirror repair)"]):
    rows = [json.loads(x) for x in open(f"runs/mirror-repair/{arm}-24405/trace.jsonl")]
    t = [r["time_s"] for r in rows]
    ax.plot(t, [r["labella"]["angles_rad"][0] for r in rows], color="#2a6fdb", lw=2, label="left lip / 左唇")
    ax.plot(t, [r["labella"]["angles_rad"][1] for r in rows], color="#d9622b", lw=2, label="right lip / 右唇")
    ax.set_title(title, fontsize=11); ax.set_xlabel("time (s)"); ax.grid(alpha=.25)
axes[0].set_ylabel("lip opening (rad)"); axes[1].legend(loc="upper left", frameon=False)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
fig.suptitle("Seed 24405, 3 s near sugar: mouth lips opening", fontsize=12)
fig.tight_layout(); fig.savefig("docs/results/2026-12-04-mirror-repair-lips.png", dpi=130)
