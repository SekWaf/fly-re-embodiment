"""OBSERVATION, not a test (written after Stage 1/2 results; not registered).

For each Roadrunner relay with R > 0 and each command cell, split the change in synaptic input caused by smell while
Roadrunner rests at 6 Hz (D = 6Hz/both - 6Hz/none) into presynaptic cell types, using the Stage 1 per-cell spike
vectors (16 seeds) and raw signed synapse counts (spikes x synapses; sign from transmitter). Output:
results/obs_input_split.json and a printed table.
"""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import MANIFEST, RESULTS, ROOT, load_json  # noqa: E402

from fly_reembodiment.brain import malecns  # noqa: E402

os.chdir(ROOT)
config = load_json(MANIFEST)["config"]
dataset = Path(config["dataset_path"])
table = malecns.annotations(dataset)
tx = pd.read_feather(malecns.checked_file(dataset, malecns.TRANSMITTERS), columns=["body", "consensus_nt"])
tx.body = tx.body.astype(str)
transmitters = tx.set_index("body").consensus_nt.reindex(table.index)
signs = transmitters.map(malecns.SIGNS).fillna(0).to_numpy(dtype=np.int8)
with pa.memory_map(str(malecns.checked_file(dataset, malecns.CONNECTIONS)), "r") as handle:
    pre, post, counts, _ = malecns._signed_connections(
        pa.ipc.open_file(handle), pd.Index(table.index.astype(np.int64)), signs
    )
ids = table.index.astype(str).to_numpy()
types = table["type"].fillna("").astype(str).to_numpy() if "type" in table else table.cell_type.astype(str).to_numpy()

s1 = json.load(open(RESULTS / "stage1" / "score.json"))
targets = {r["id"]: f'{r["type"]}-{r["side"][0]}' for r in s1["relays"] if r["R"]["mean"] > 0.5}
targets |= {"10045": "DNg100-l", "10056": "DNg100-r", "13805": "DNg97-l", "230783": "DNg97-r"}

order = json.load(open(RESULTS / "cells.json"))["cell_ids"]
pos = {c: i for i, c in enumerate(order)}
seeds = s1["seeds"]


def vec(arm, seed):
    with np.load(RESULTS / "stage1" / "trials" / "none" / f"{arm}-{seed}.npz") as z:
        key = [k for k in z.files if "count" in k][0]
        return z[key].astype(float)


diff = np.mean([vec("6hz-both", s) - vec("6hz-none", s) for s in seeds], axis=0)  # spikes per 2 s
diff_off = np.mean([vec("0hz-both", s) - vec("0hz-none", s) for s in seeds], axis=0)
table_pos = np.array([pos.get(c, -1) for c in ids])

out = {}
for tid, name in targets.items():
    ti = table.index.get_loc(tid) if tid in table.index else table.index.get_loc(int(tid))
    m = post == ti
    p, w = pre[m], counts[m]  # w signed synapse counts
    rows = defaultdict(lambda: [0.0, 0.0])
    for pi, wi in zip(p, w):
        j = table_pos[pi]
        if j < 0:
            continue
        rows[types[pi] or ids[pi]][0] += wi * diff[j] / 2.0  # synapse-weighted Hz change, RRN at 6 Hz
        rows[types[pi] or ids[pi]][1] += wi * diff_off[j] / 2.0  # same, RRN off
    inh = sum(v[0] for v in rows.values() if v[0] < 0)
    exc = sum(v[0] for v in rows.values() if v[0] > 0)
    top_inh = sorted(rows.items(), key=lambda kv: kv[1][0])[:6]
    top_exc = sorted(rows.items(), key=lambda kv: -kv[1][0])[:4]
    out[name] = {"inh_change": inh, "exc_change": exc,
                 "top_inh": [(k, round(v[0], 1), round(v[1], 1)) for k, v in top_inh],
                 "top_exc": [(k, round(v[0], 1), round(v[1], 1)) for k, v in top_exc]}
    print(f"{name:12} inh {inh:9.1f} exc {exc:+9.1f} | inh: " +
          ", ".join(f"{k} {a:.0f} (off {b:.0f})" for k, (a, b) in [(k, v[0:2]) for k, v in top_inh][:4]))
json.dump(out, open(RESULTS / "obs_input_split.json", "w"), indent=1)
