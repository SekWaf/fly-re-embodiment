"""Observation (no new runs): in the walking-mode test (runs/walkmode), right wind nearly silences both DNa02
cells while left wind lowers them a little. Which senders' input to DNa02 changes with wind side?
Input = signed model weight x sender spikes (4 s), summed per sender type and side, per DNa02 side.
Ranks candidates only (ignores timing); mean over 8 seeds per arm, walking mode on."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402

table, pre, post, w = model_graph()
ids = table.index.astype(str)
kind = table.type.fillna("").astype(str).to_numpy()
side = np.array(["L" if s == "L" else "R" if s == "R" else "?" for s in __import__("fly_reembodiment.brain.malecns", fromlist=["_side"])._side(table)])
rows, counts, nid = [], [], None
for f in ("runs/walkmode/w1", "runs/walkmode/w2"):
    z = np.load(Path(f) / "all_counts.npz"); rows += json.loads((Path(f) / "trials.json").read_text())["rows"]
    counts.append(z["counts"]); nid = z["neuron_ids"].astype(str)
counts = np.concatenate(counts).astype(float)
order = pd.Series(np.arange(len(nid)), index=nid).reindex(ids).to_numpy()
assert not np.isnan(order.astype(float)).any(), "id mismatch"
counts = counts[:, order]
odor = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
def arm(wind, drive="on"):
    sel = [i for i, r in enumerate(rows) if r["drive"] == drive and abs(r["odor"] - odor) < 1e-9 and r["wind"] == wind]
    return counts[sel].mean(0)
A = {wd: arm(wd) for wd in ("off", "left", "right")}
tgt = {s: np.where((kind == "DNa02") & (side == s))[0] for s in ("L", "R")}
print("DNa02 spikes (4 s):", {wd: [A[wd][tgt[s]].sum().round(1) for s in "LR"] for wd in A})
out = []
for s, cells in tgt.items():
    m = np.isin(post, cells)
    p, ww = pre[m], w[m]
    lab = pd.Series([f"{kind[i] or '?'}_{side[i]}" for i in p])
    for wd in A:
        out.append(pd.Series(ww * A[wd][p]).groupby(lab.values).sum().rename(f"DNa02{s} {wd}"))
df = pd.concat(out, axis=1).fillna(0)
for s in "LR":
    df[f"{s} right-off"] = df[f"DNa02{s} right"] - df[f"DNa02{s} off"]
    df[f"{s} left-off"] = df[f"DNa02{s} left"] - df[f"DNa02{s} off"]
cols = [c for c in df.columns if "-off" in c] + [f"DNa02{s} off" for s in "LR"]
key = df[["L right-off", "R right-off"]].abs().max(1)
print(f"\nsmell {odor:g}: top senders by change in right wind (input = weight x spikes)")
print(df.loc[key.sort_values(ascending=False).index[:20], cols].round(0).to_string())
print("\nnet input totals:\n", df[[c for c in df.columns if c.startswith("DNa02")]].sum().round(0).to_string())
df.to_csv(f"runs/walkmode/dna02_inputs_odor{odor:g}.csv")
