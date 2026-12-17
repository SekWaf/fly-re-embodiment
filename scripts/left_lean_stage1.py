#!/usr/bin/env python3
"""Stage 1 of docs/tracks/left-lean-trace-PLAN.md: rank lopsided cell types between the smell
relays and the turn cells.

    .venv/Scripts/python.exe scripts/left_lean_stage1.py runs/left-lean/stage1/L17
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

DATASET = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
SIGNS = {"acetylcholine": 1, "gaba": -1, "glutamate": -1, "histamine": -1}
MIN_SYN = 5


def main(argv=None) -> int:
    folder = Path((argv or sys.argv[1:])[0])
    data = json.loads((folder / "trials.json").read_text(encoding="utf-8"))
    npz = np.load(folder / "all_counts.npz")
    counts = npz["counts"].astype(float)
    ids_str = npz["neuron_ids"].astype(str)
    ids = ids_str.astype(np.int64)
    rows = data["rows"]
    levels = {r["level"] for r in rows}
    assert len(levels) == 1, "one smell level per folder"
    seeds = sorted({r["seed"] for r in rows})

    from fly_reembodiment.brain import malecns

    table = malecns.annotations(DATASET)
    table.index = table.index.astype(str)
    side = table.side.reindex(ids_str).to_numpy(dtype=object)
    kind = table.type.reindex(ids_str).fillna("").to_numpy(dtype=object)
    assert (kind != "").mean() > 0.5, "annotation lookup failed"

    def trial(seed, arm):
        k = next(i for i, r in enumerate(rows) if r["seed"] == seed and r["arm"] == arm)
        return counts[k]

    evoked = np.array([trial(s, "both") - trial(s, "none") for s in seeds])  # seeds x cells

    # wiring: signed, >= MIN_SYN synapses, cells in the brain only
    w = pd.read_feather(DATASET / "connectome-weights-male-cns-v1.0-minconf-0.5.feather")
    nt = pd.read_feather(DATASET / "body-neurotransmitters-male-cns-v1.0.feather")
    sign = nt.set_index("body").consensus_nt.map(SIGNS)
    index = pd.Series(np.arange(len(ids)), index=ids)
    w = w[w.body_pre.isin(index.index) & w.body_post.isin(index.index)]
    total_all = np.bincount(index[w.body_post].to_numpy(), weights=w.weight.to_numpy(), minlength=len(ids))
    w = w[w.weight >= MIN_SYN]
    s = sign.reindex(w.body_pre).fillna(0).to_numpy()
    pre, post = index[w.body_pre].to_numpy(), index[w.body_post].to_numpy()
    n = len(ids)
    W = sp.csr_matrix((w.weight.to_numpy() * s, (pre, post)), shape=(n, n))
    total_in = np.where(total_all > 0, total_all, 1.0)
    unsigned_share = float((s == 0).mean())

    dna02 = {sd: int(np.flatnonzero((kind == "DNa02") & (side == sd))[0]) for sd in ("left", "right")}

    def drive(col):  # direct + two-step signed drive onto one cell
        direct = np.asarray(W[:, col].todense()).ravel()
        two = W @ (direct / total_in)  # i -> j -> DNa02, scaled by j's total input
        return direct + two

    lean_drive = drive(dna02["left"]) - drive(dna02["right"])  # per cell, + = pushes left
    ev = evoked.mean(axis=0)
    push_cell = ev * lean_drive

    out = []
    for t in sorted(set(kind) - {""}):
        cells = kind == t
        l, r = cells & (side == "left"), cells & (side == "right")
        if not l.any() or not r.any():
            continue
        L, R = evoked[:, l].sum(axis=1), evoked[:, r].sum(axis=1)
        pl, pr = L / l.sum(), R / r.sum()  # per-cell
        d = pl - pr
        se = d.std(ddof=1) / np.sqrt(len(d)) if d.std() > 0 else 0.0
        out.append({
            "type": t, "n_left": int(l.sum()), "n_right": int(r.sum()),
            "n_no_side": int((cells & (side != "left") & (side != "right")).sum()),
            "unequal_counts": bool(l.sum() != r.sum()),
            "evoked_left": float(L.mean()), "evoked_right": float(R.mean()),
            "per_cell_diff": float(d.mean()), "per_cell_diff_se": float(se),
            "push_left_cells": float(push_cell[l].sum()),
            "push_right_cells": float(push_cell[r].sum()),
            "lean_push": float(push_cell[cells].sum()),
        })
    df = pd.DataFrame(out)
    pool = df[~df.type.isin(["DNa01", "DNa02"])]
    cand = pool[pool.lean_push > 0].sort_values("lean_push", ascending=False)
    df.to_csv(folder / "types.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"level {levels.pop()}; {len(df)} two-sided types; unsigned share of >=5-synapse "
          f"connections {unsigned_share:.3f}")
    print("Left DNa02 / right DNa02 evoked spikes:",
          round(float(ev[dna02['left']]), 2), round(float(ev[dna02['right']]), 2))
    cols = ["type", "n_left", "n_right", "n_no_side", "evoked_left", "evoked_right",
            "push_left_cells", "push_right_cells", "lean_push"]
    print("Top lean push (toward left):")
    print(cand[cols].head(12).round(1).to_string(index=False))
    print("Top push toward right (for context):")
    print(pool.sort_values("lean_push")[cols].head(6).round(1).to_string(index=False))
    print("Total push all types:", round(float(push_cell.sum()), 1))
    (folder / "candidates.json").write_text(json.dumps(
        {"top3": cand.type.head(3).tolist(), "unsigned_share": unsigned_share,
         "total_push": float(push_cell.sum())}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
