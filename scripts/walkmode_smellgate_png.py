"""Picture for docs/tracks/walkmode-smellgate-PLAN.md: absolute yaw per arm, smell vs no smell (review 2026-12-08:
the per-condition wind-off baseline moves with smell, so absolute yaw is shown)."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

rows = []
for w in ("w1", "w2"):
    rows += json.loads(Path(f"runs/walkmode-smellgate/{w}/trials.json").read_text())["rows"]
yaw = pd.DataFrame(rows).pivot(index="seed", columns="arm", values="yaw_deg_s")
fig, ax = plt.subplots(figsize=(11, 5.8))
winds = [("no wind", "off"), ("left antenna\nwind cells only", "E_left"), ("wind from\nthe right", "matched_right"),
         ("wind from\nthe left", "matched_left")]
x = np.arange(len(winds))
for sm, col, off, lab in (("smell", "#3a8f4a", -0.2, "with food smell"), ("nosmell", "#9aa4ad", 0.2, "no smell")):
    v = [yaw[f"{w}|{sm}"] for _, w in winds]
    ax.bar(x + off, [a.mean() for a in v], 0.38, yerr=[a.std(ddof=1) for a in v], capsize=4, color=col, label=lab)
for i, (_, w) in enumerate(winds):
    d = yaw[f"{w}|smell"] - yaw[f"{w}|nosmell"]
    ax.text(i, 34, f"smell minus no smell:\n{d.mean():+.1f} deg/s (spread {d.std(ddof=1):.0f})", ha="center", fontsize=8.5,
            color="#444")
ax.axhline(0, color="#666", lw=0.8)
ax.set_xticks(x, [w[0] for w in winds], fontsize=9.5)
ax.set_ylim(-55, 45)
ax.set_ylabel("brain's turn command, deg/s (+ = left, - = right)\nbar = mean and spread, 12 runs")
ax.grid(axis="y", color="#e8e8e8")
ax.legend(fontsize=9, loc="lower right")
ax.set_title("Held still, turn cells at walking rate. Food smell alone tilts the brain about 15 deg/s to the left; with wind on, the turn is\n"
             "about the same with or without smell. So smell does not switch on a wind turn here, as it does in a real fly. Exploratory.",
             fontsize=10.5)
fig.tight_layout()
fig.savefig("docs/results/2026-12-08-wind-smell-gating.png", dpi=120, bbox_inches="tight")
print("ok")
