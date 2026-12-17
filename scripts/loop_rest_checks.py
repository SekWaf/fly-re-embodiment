"""Observation (saved spike counts, no new run): advisor 5 checks. (1) Wind-off and wind spikes of the loop cells per side
per seed in walkmode-groups (no mirror, seeds 145-156), walkmode-silence (none arms) and walkmode-mirror (157-168).
(2) Cell counts and total signed input per side for AMMC012, PS234, PS261 (model graph, no mirror)."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, "scripts")
from fly_reembodiment.brain import malecns  # noqa: E402

t = malecns.annotations(Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")); t.index = t.index.astype(str)
LOOP = ["PS196_a", "PS047_b", "PS234", "PS261", "WEDPN16_d", "PS059"]
for run, arms in (("walkmode-groups", ("off", "E_left", "E_right")), ("walkmode-silence", ("off|none", "E_left|none")),
                  ("walkmode-mirror", ("off", "E_left", "E_right"))):
    rows, C = [], []
    for wk in ("w1", "w2"):
        d = json.loads(Path(f"runs/{run}/{wk}/trials.json").read_text()); rows += d["rows"]
        z = np.load(f"runs/{run}/{wk}/all_counts.npz"); C.append(z["counts"]); ids = z["neuron_ids"].astype(str)
    C = np.concatenate(C).astype(float)
    ty = t["type"].fillna("").reindex(ids).fillna("").astype(str).to_numpy()
    sd = pd.Series(malecns._side(t), index=t.index).reindex(ids).fillna("").to_numpy()
    arm = np.array([r["arm"] for r in rows]); seed = np.array([r["seed"] for r in rows])
    print(f"\n== {run} (spikes per 4 s summed over the type's cells on that side; per seed) ==")
    for T in LOOP:
        for s in ("L", "R"):
            m = (ty == T) & (sd == s)
            line = []
            for a in arms:
                v = [C[(arm == a) & (seed == k)][:, m].sum() for k in sorted(set(seed))]
                line.append(f"{a}: " + " ".join(f"{x:3.0f}" for x in v))
            print(f"{T}_{s}: " + " | ".join(line))
from lean_audit_inputs import model_graph  # noqa: E402
table, pre, post, w = model_graph()
kind = table.type.fillna("").astype(str).to_numpy(); side = np.array(malecns._side(table))
print("\n== counts and total input per side (model graph, signed synapses) ==")
for T in ("AMMC012", "PS234", "PS261", "PS196_a", "PS047_a", "PS047_b"):
    for s in ("L", "R"):
        c = np.flatnonzero((kind == T) & (side == s)); m = np.isin(post, c)
        print(f"{T}_{s}: cells {len(c)}, exc in {w[m & (w > 0)].sum():.0f}, inh in {w[m & (w < 0)].sum():.0f}, out {np.abs(w[np.isin(pre, c)]).sum():.0f}")
