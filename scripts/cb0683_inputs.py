#!/usr/bin/env python3
"""Post-hoc observation (mirror-match follow-up): split the evoked input of the left CB0683
(left-only smell) and the mirrored right CB0683 (right-only smell) by presynaptic type.

input from a sender type = sum over its cells of signed synapses x evoked spikes (arm - none),
mean over seeds. Wiring is mirrored, so any left/right difference comes from the senders' firing.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/cb0683_inputs.py runs/mirror-match
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from fly_reembodiment.brain import malecns as m

DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
LEFT_ID, RIGHT_ID = 527409, 9000527409


def main():
    folder = Path(sys.argv[1])
    rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
    z = np.load(folder / "all_counts.npz")
    counts = z["counts"].astype(float)
    ids = z["neuron_ids"].astype(np.int64)
    seeds = sorted({r["seed"] for r in rows})
    idx = {(r["seed"], r["arm"]): i for i, r in enumerate(rows)}
    arm = {a: counts[[idx[(s, a)] for s in seeds]] for a in ("none", "left", "right", "both")}

    table = m.annotations(DATASET)
    tr = pd.read_feather(m.checked_file(DATASET, m.TRANSMITTERS), columns=["body", "consensus_nt"])
    tr.body = tr.body.astype(str)
    signs = tr.set_index("body").consensus_nt.reindex(table.index).map(m.SIGNS).fillna(0).to_numpy(np.int8)
    index = pd.Index(table.index.astype(np.int64))
    with pa.memory_map(str(m.checked_file(DATASET, m.CONNECTIONS)), "r") as h:
        pre, post, cnt, _ = m._signed_connections(pa.ipc.open_file(h), index, signs)
    table2, pre, post, cnt, _ = m.mirror_missing_cells(table, pre, post, cnt)
    order = pd.Index(table2.index.astype(np.int64))
    assert (order.to_numpy() == ids).all(), "cell order differs from the recording"
    kind = table2.type.fillna("?").to_numpy(object)
    side = table2.side.to_numpy(object)

    out = {}
    for name, cell, a in (("left_cell_left_smell", LEFT_ID, "left"), ("right_cell_right_smell", RIGHT_ID, "right"),
                          ("left_cell_both", LEFT_ID, "both"), ("right_cell_both", RIGHT_ID, "both")):
        k = order.get_loc(cell)
        sel = post == k
        p, w = pre[sel], cnt[sel].astype(float)
        evoked = (arm[a] - arm["none"])[:, p]            # seeds x senders
        drive = evoked * w                               # signed
        df = pd.DataFrame({"type": kind[p], "side": side[p], "syn": w})
        per = pd.DataFrame(drive.T).assign(type=kind[p]).groupby("type").sum()
        out[name] = pd.DataFrame({"drive": per.mean(1), "se": per.std(1, ddof=1) / np.sqrt(len(seeds)),
                                  "syn": df.groupby("type").syn.sum()})
        print(f"{name}: own spikes {(arm[a] - arm['none'])[:, k].mean():.1f}, "
              f"net input {drive.sum(1).mean():.0f} (+{drive.clip(0).sum(1).mean():.0f} / {drive.clip(max=0).sum(1).mean():.0f})")
    L, R = out["left_cell_left_smell"], out["right_cell_right_smell"]
    j = L.join(R, lsuffix="_L", rsuffix="_R", how="outer").fillna(0)
    j["diff"] = j.drive_L - j.drive_R
    j = j.reindex(j["diff"].abs().sort_values(ascending=False).index)
    pd.set_option("display.width", 200)
    print("\nSender types, largest left-minus-right difference in evoked input (signed synapses x spikes):")
    print(j.head(20).round(1).to_string())
    j.to_csv(folder / "cb0683_inputs.csv")
    Lb, Rb = out["left_cell_both"], out["right_cell_both"]
    jb = Lb.join(Rb, lsuffix="_L", rsuffix="_R", how="outer").fillna(0)
    jb["diff"] = jb.drive_L - jb.drive_R
    print("\nEqual smell on both antennae, largest differences:")
    print(jb.reindex(jb["diff"].abs().sort_values(ascending=False).index).head(12).round(1).to_string())


if __name__ == "__main__":
    main()
