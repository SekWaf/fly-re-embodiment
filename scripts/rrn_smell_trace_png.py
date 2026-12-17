"""Picture for the smell-by-Roadrunner trace (docs/tracks/rrn-smell-trace-PLAN.md)."""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
s2 = json.load(open(ROOT / "runs/rrn-smell-trace/results/stage2/score.json"))
OUT = ROOT / "docs/results/2026-12-10-smell-roadrunner-trace.png"

INK, MUTED, GRID = "#1f2328", "#59636e", "#d0d7de"
BLUE, ORANGE = "#2a6fdb", "#d9822b"

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.4), gridspec_kw={"width_ratios": [1, 1.25]})

# Left: walking-command rate in the four baseline arms (no silencing), 12 seeds.
desc = s2["descriptive"]["none"]
def four(arm):
    c = desc[arm]["cell_hz_by_side"]
    return np.mean([c[t][s]["mean"] for t in ("DNg100", "DNg97") for s in ("left", "right")])
x = np.arange(2)
off = [four("0hz-none"), four("0hz-both")]
on = [four("6hz-none"), four("6hz-both")]
w = 0.36
a1.bar(x - w / 2, off, w, color=BLUE, label="Roadrunner silent")
a1.bar(x + w / 2, on, w, color=ORANGE, label="Roadrunner at measured rest (6/s)")
for xi, v in zip(x - w / 2, off):
    a1.text(xi, v + 0.08, f"{v:.1f}", ha="center", color=INK, fontsize=10)
for xi, v in zip(x + w / 2, on):
    a1.text(xi, v + 0.08, f"{v:.1f}", ha="center", color=INK, fontsize=10)
a1.set_xticks(x, ["no food smell", "food smell"])
a1.set_ylabel("walk-command cells, spikes per second")
a1.set_title("Smell adds to the walk command only\nwhen Roadrunner is silent", color=INK, fontsize=12)
a1.legend(frameon=False, loc="upper left", fontsize=9)
a1.set_ylim(0, max(on + off) * 1.45)

# Right: the interaction (how much less smell adds when Roadrunner rests) per silencing arm, with seeds.
arms = [("nothing silenced", s2["baseline_replication"])]
for k, c in s2["candidates"].items():
    arms.append((f"{k} silenced", c["interaction_hz"]))
rng = np.random.default_rng(0)
for i, (name, d) in enumerate(arms):
    vals = np.array(list(d["by_seed"].values()))
    a2.bar(i, d["mean"], 0.6, color=GRID if i else MUTED, zorder=1)
    a2.errorbar(i, d["mean"], yerr=d["sample_sd"], color=INK, capsize=4, zorder=3)
    a2.scatter(i + rng.uniform(-0.18, 0.18, len(vals)), vals, s=14, color=INK, zorder=4)
    a2.text(i, 0.35, f'{d["mean"]:.1f} ± {d["sample_sd"]:.1f}', ha="center", color=INK, fontsize=9)
half = s2["baseline_replication"]["mean"] / 2
a2.axhline(half, color=ORANGE, ls="--", lw=1.5, label="pass line: silencing removes half the loss")
a2.legend(frameon=False, loc="lower right", fontsize=9)
a2.axhline(0, color=INK, lw=0.8)
a2.set_xticks(range(len(arms)), [a for a, _ in arms], fontsize=9)
a2.set_ylabel("smell's lost contribution, spikes per second")
a2.set_ylim(-10, 1.2)
a2.set_title("Silencing the top three inhibitory suspects\ndoes not bring it back (12 seeds each)", color=INK,
             fontsize=12)
for ax in (a1, a2):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors=MUTED)
    ax.yaxis.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
fig.suptitle("Held still, 2 s per trial, male brain model. Walk command = mean of DNg100 and DNg97, both sides.",
             color=MUTED, fontsize=9.5, y=0.03)
fig.tight_layout(rect=(0, 0.07, 1, 1))
fig.savefig(OUT, dpi=150)
print(OUT)
