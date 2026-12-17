"""Top-down path of the two walking-test videos (typical run and the earlier outlier), fly drawn each second."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = (("runs/steer-pilot/results/active-24200-left", "New video (typical run): creeps 4.1 mm forward in 8 s"),
        ("runs/steer-pilot/results/active-24201-left", "Earlier video (outlier): 1.3 mm, then stops at about 2 s"))
fig, axes = plt.subplots(1, 2, figsize=(12, 6))
for ax, (run, title) in zip(axes, RUNS):
    rows = [json.loads(x) for x in (Path(run) / "trace.jsonl").read_text().splitlines()]
    t0 = rows[0]["time_s"] if "time_s" in rows[0] else 0.0
    xy = [r["position_mm"][:2] for r in rows]
    x0, y0 = xy[0]
    ax.plot([p[0] - x0 for p in xy], [p[1] - y0 for p in xy], color="#2a78c2", lw=2)
    n = len(rows)
    for k in range(0, 9):
        i = min(n - 1, round(k * (n - 1) / 8))
        ax.plot(xy[i][0] - x0, xy[i][1] - y0, "o", color="#e08a2c", ms=6)
        if run.endswith("24201-left") and k > 2: continue
        ax.annotate(f"{k}s", (xy[i][0] - x0, xy[i][1] - y0), textcoords="offset points", xytext=(4, -12), fontsize=8)
    if run.endswith("24201-left"): ax.annotate("2-8 s: stopped here", (xy[-1][0] - x0, xy[-1][1] - y0), textcoords="offset points", xytext=(6, 8), fontsize=9)
    ax.plot(0.55, 12, "o", ms=16, color="#f2c14e", mec="#9a7a1c")
    ax.annotate("food", (0.55, 12), textcoords="offset points", xytext=(10, -4))
    ax.annotate("", xy=(2.5, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", lw=1.5))
    ax.set_xlim(-4, 14); ax.set_ylim(-4, 14); ax.set_aspect("equal"); ax.grid(color="#e3e3e3")
    ax.set_title(title, fontsize=11); ax.set_xlabel("mm (forward = start facing, arrow)")
axes[0].set_ylabel("mm (left)")
fig.suptitle("Seen from above, 8 s, food smell on: the fly creeps forward (about half a mm per second) and does not turn to the food on its left\n"
             "(a fly is about 2.5 mm long; orange dots = position each second)", fontsize=12)
fig.tight_layout()
fig.savefig("docs/results/2026-12-07-walking-fly-video-paths.png", dpi=120, bbox_inches="tight")
