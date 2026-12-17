"""Picture: what excites the turn cells (DNa02) and which of those inputs are silent in the model.
Data: runs/orchestra/r6/dna02-input-audit/direct_type_rates.tsv (helper B, 12 held-still seeds, no wind).
Out: docs/results/2026-12-08-turn-cell-inputs.png
"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d = pd.read_csv("runs/orchestra/r6/dna02-input-audit/direct_type_rates.tsv", sep="\t")
e = d[d.sign == "+"]
g = e.groupby("type").agg(w=("exc_weight", "sum"), ws=("exc_weight_from_silent", "sum"),
                          grp=("group", "first"), sc=("superclass", "first")).sort_values("w", ascending=False)
top = g.head(16).iloc[::-1]
src = {"AN03A008": "leg touch sensors (via cord)", "AN04B003": "leg position sensors (via cord)",
       "PFL3": "navigation centre", "LLPC1": "vision"}
def label(t, r):
    if t in src: return src[t]
    if t.startswith("AOTU"): return "vision"
    if r.grp == "LAL": return "turning area"
    if r.grp == "descending": return "other descending cell"
    return "other brain cell"
total, silent = e.exc_weight.sum(), e.exc_weight_from_silent.sum()
leg = g.loc[["AN03A008", "AN04B003"], "w"].sum()

fig, ax = plt.subplots(figsize=(11, 7.2), dpi=130)
y = range(len(top))
active = top.w - top.ws
ax.barh(y, top.ws, color="#c9c9c9", edgecolor="white", label="silent in our model (< 0.5 spikes/s)")
ax.barh(y, active, left=top.ws, color="#2a78c4", edgecolor="white", label="firing in our model")
for i, (t, r) in enumerate(top.iterrows()):
    ax.text(r.w + 15, i, label(t, r), va="center", fontsize=9,
            color="#b03a2e" if t in ("AN03A008", "AN04B003") else "#333")
ax.set_yticks(list(y)); ax.set_yticklabels(top.index, fontsize=9)
ax.set_xlabel("synapses onto the two turn cells (left + right), excitatory")
ax.set_xlim(0, 2100)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="lower right", frameon=False, fontsize=9)
ax.set_title("What excites the turn cells, and what is silent in our model (fly held still, smell on, no wind)",
             fontsize=11, loc="left")
fig.text(0.01, 0.015,
         f"All excitatory inputs: {total:,} synapses; {silent/total:.0%} come from cells that are silent in the model.\n"
         f"Largest single source: leg sensors relayed up from the cord ({leg:,} synapses, {leg/total:.0%}); "
         "the simulated body never feeds them.\n"
         "Top 16 of 1,500+ input types shown. Observation, not a test: 12 seeds, 4 s each, with the hand-set walking drive on the turn cells.",
         fontsize=8.5, color="#444")
plt.tight_layout(rect=(0, 0.08, 1, 1))
plt.savefig("docs/results/2026-12-08-turn-cell-inputs.png")
print("ok")
