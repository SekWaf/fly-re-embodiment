#!/usr/bin/env python3
"""Outside audit (observation only): read a still-fly recording with every cell's spike count
and show where left and right differ.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/lean_audit_inputs.py runs/mirror-match rest
    PYTHONPATH=src .venv/Scripts/python.exe scripts/lean_audit_inputs.py runs/mirror-match inputs LHPD2a1 CB0683 DNa02

rest    cells that fire without any smell: local antennal-lobe cells, sense-organ cells that got
        no stimulus, and the cell types that fire on one side only.
inputs  for each named cell type: spikes of its left and right cells in each arm, and its input
        split by sender type (signed synapses x sender spikes, model weights: mirrored CB0683,
        'measured' antennal lobe, smell hunger gains), left cells vs right cells, mirrored
        (own = smell on the cell's own side, cross = other side).
Sums of synapses x spikes ignore spike timing; they rank candidates and prove nothing.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

from fly_reembodiment import hunger
from fly_reembodiment.brain import antennal_lobe, malecns

DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
ARMS = ("none", "left", "right", "both")
FLIP = {"left": "right", "right": "left"}


def model_graph(hunger_hours=24.0):
    table = malecns.annotations(DATASET)
    tr = pd.read_feather(malecns.checked_file(DATASET, malecns.TRANSMITTERS), columns=["body", "consensus_nt"])
    tr.body = tr.body.astype(str)
    nt = tr.set_index("body").consensus_nt.reindex(table.index)
    signs = nt.map(malecns.SIGNS).fillna(0).to_numpy(np.int8)
    index = pd.Index(table.index.astype(np.int64))
    with pa.memory_map(str(malecns.checked_file(DATASET, malecns.CONNECTIONS)), "r") as handle:
        pre, post, w, _ = malecns._signed_connections(pa.ipc.open_file(handle), index, signs)
    table = table.assign(nt=nt)
    table, pre, post, w, _ = malecns.mirror_missing_cells(table, pre, post, w)
    kind = table.type.fillna("").to_numpy(dtype=object)
    cls = table["class"].fillna("").to_numpy(dtype=object)
    orn = np.array([k.startswith("ORN_") for k in kind])
    glom = antennal_lobe.glomerulus(pd.Series(kind))
    exc = w > 0
    pc, qc, pg, qg = cls[pre], cls[post], glom[pre], glom[post]
    removed = (exc & (pc == "ALLN") & (qc == "ALPN")) | (
        exc & (pc == "ALPN") & (qc == "ALPN") & (pg != "") & (qg != "") & (pg != qg)) | (exc & orn[post])
    w = np.where(removed, 0.0, w)
    for g, f in hunger.gains(hunger_hours).items():
        w[kind[pre] == f"ORN_{g}"] *= f
    return table, pre, post, w


def recording(folder):
    rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
    z = np.load(folder / "all_counts.npz")
    counts, ids = z["counts"].astype(float), z["neuron_ids"].astype(str)
    return {a: np.array([counts[i] for i, r in enumerate(rows) if r["arm"] == a]).mean(0) for a in ARMS}, ids


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    folder, mode, names = Path(argv[0]), argv[1], argv[2:]
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    table, pre, post, w = model_graph()
    arm, ids = recording(folder)
    if not (table.index.to_numpy() == ids).all():
        raise ValueError("cell order differs from the recording")
    kind = table.type.fillna("?").to_numpy(dtype=object)
    side = table.side.to_numpy(dtype=object)
    table = table.assign(kind=kind, **{a: arm[a] for a in ARMS})

    if mode == "rest":
        al = table[table["class"] == "ALLN"]
        g = al.groupby("kind").agg(cells=("none", "size"), transmitter=("nt", "first"),
                                   rest_hz=("none", lambda s: s.mean() / 2), smell_hz=("both", lambda s: s.mean() / 2))
        print("Local antennal-lobe cells, firing with no smell (Hz per cell), top 20:")
        print(g.sort_values("rest_hz", ascending=False).head(20).round(0).to_string())
        print("local cells above 100 Hz with no smell:", int((al.none > 200).sum()), "of", len(al),
              "| by transmitter label:", al[al.none > 200].nt.value_counts().to_dict())
        s = table[table.superclass.fillna("").str.contains("sensory") & ~table.kind.str.startswith("ORN_")]
        g = s.groupby(["kind", "side"], dropna=False).agg(cells=("none", "size"), rest_spikes=("none", "sum"))
        print("\nSense-organ cells that get no stimulus yet fire (spikes in 2 s, summed over cells):")
        print(g[g.rest_spikes > 5].round(0).to_string())
        x = table[table.side.notna() & ~table.superclass.fillna("").str.contains("sensory")]
        g = x.groupby(["kind", "side"]).none.sum().unstack("side").fillna(0)
        g["right_minus_left"] = g.right - g.left
        g["class"] = x.groupby("kind")["class"].first()
        g["superclass"] = x.groupby("kind").superclass.first()
        print("\nNo smell: cell types firing more on the right (spikes in 2 s):")
        print(g.sort_values("right_minus_left", ascending=False).head(30).round(0).to_string())
        print("\nNo smell: cell types firing more on the left:")
        print(g.sort_values("right_minus_left").head(15).round(0).to_string())
        print("\nNo smell, all non-sensory cells: left", round(x[x.side == "left"].none.sum()),
              "right", round(x[x.side == "right"].none.sum()), "spikes in 2 s")
        orn = table[table.kind.str.startswith("ORN_")]
        print("smell receptor cells by side label:", orn.side.fillna("no label").value_counts().to_dict(),
              "| spikes per cell with no smell (set rate 8 Hz = 16):",
              orn.groupby(orn.side.fillna("no label")).none.mean().round(1).to_dict())
        return 0

    for typ in names:
        out = {}
        for s in ("left", "right"):
            cells = np.flatnonzero((kind == typ) & (side == s))
            m = np.isin(post, cells)
            p, ww = pre[m], w[m]
            rel = np.where(side[p] == s, "same", np.where(side[p] == FLIP[s], "other", "mid"))
            df = pd.DataFrame({"sender": kind[p], "sender_side": rel, "syn": ww})
            own, cross = s, FLIP[s]
            for label, a in (("none", "none"), ("own", own), ("cross", cross), ("both", "both")):
                df[label] = arm[a][p] * ww
            out[s] = df.groupby(["sender", "sender_side"]).sum()
            print(f"{typ} {s} ({len(cells)} cells): spikes none {arm['none'][cells].sum():.1f}, "
                  f"own-side smell {arm[own][cells].sum():.1f}, other-side smell {arm[cross][cells].sum():.1f}, "
                  f"both {arm['both'][cells].sum():.1f}; input synapses +{ww[ww > 0].sum():.0f} / -{-ww[ww < 0].sum():.0f}; "
                  f"input in 'both' +{df.both[df.syn > 0].sum():.0f} / {df.both[df.syn < 0].sum():.0f}")
        merged = out["left"].join(out["right"], how="outer", lsuffix="_L", rsuffix="_R").fillna(0)
        merged["both_L_minus_R"] = merged.both_L - merged.both_R
        order = merged.both_L_minus_R.abs().sort_values(ascending=False).index
        print(merged.reindex(order)[["syn_L", "syn_R", "none_L", "none_R", "own_L", "own_R", "cross_L",
                                      "cross_R", "both_L", "both_R", "both_L_minus_R"]].head(14).round(0).to_string())
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
