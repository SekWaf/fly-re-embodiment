#!/usr/bin/env python3
"""Analysis for docs/tracks/mirror-match-PLAN.md: where do left and right stop matching?

    .venv/Scripts/python.exe scripts/mirror_match.py runs/mirror-match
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
    rows = json.loads((folder / "trials.json").read_text(encoding="utf-8"))["rows"]
    z = np.load(folder / "all_counts.npz")
    counts = z["counts"].astype(float)
    ids = z["neuron_ids"].astype(str)
    seeds = sorted({r["seed"] for r in rows})

    def arm(a):
        return np.array([counts[next(i for i, r in enumerate(rows) if r["seed"] == s and r["arm"] == a)]
                         for s in seeds])

    none, left, right, both = arm("none"), arm("left"), arm("right"), arm("both")
    from fly_reembodiment.brain import malecns

    t = malecns.annotations(DATASET)
    kind = t.type.reindex(ids).fillna("").to_numpy(dtype=object)
    side = t.side.reindex(ids).to_numpy(dtype=object)
    kind[ids == "9000527409"], side[ids == "9000527409"] = "CB0683", "right"

    # lean drive (signed direct + two-step onto left minus right DNa02), annotated cells only
    w = pd.read_feather(DATASET / "connectome-weights-male-cns-v1.0-minconf-0.5.feather")
    nt = pd.read_feather(DATASET / "body-neurotransmitters-male-cns-v1.0.feather")
    sign = nt.set_index("body").consensus_nt.map(SIGNS)
    pos = pd.Series(np.arange(len(ids)), index=ids)
    w = w.assign(pre=w.body_pre.astype(str), post=w.body_post.astype(str))
    w = w[w.pre.isin(pos.index) & w.post.isin(pos.index)]
    total_in = np.bincount(pos[w.post].to_numpy(), weights=w.weight.to_numpy(), minlength=len(ids))
    total_in[total_in == 0] = 1
    w = w[w.weight >= MIN_SYN]
    s = sign.reindex(w.body_pre).fillna(0).to_numpy()
    n = len(ids)
    W = sp.csr_matrix((w.weight.to_numpy() * s, (pos[w.pre].to_numpy(), pos[w.post].to_numpy())), shape=(n, n))
    dl = int(np.flatnonzero((kind == "DNa02") & (side == "left"))[0])
    dr = int(np.flatnonzero((kind == "DNa02") & (side == "right"))[0])

    def drive(col):
        d = np.asarray(W[:, col].todense()).ravel()
        return d + W @ (d / total_in)

    lean_drive = drive(dl) - drive(dr)
    push = (both - none).mean(axis=0) * lean_drive

    inputs = np.bincount(pos[w.post].to_numpy(), weights=w.weight.to_numpy(), minlength=n)
    # per (type, side) sums via one sparse grouping matrix
    types = sorted(set(kind) - {"", "DNa01", "DNa02"})
    tix = {t_: i for i, t_ in enumerate(types)}
    cols = []
    for sd in ("left", "right"):
        rr = [i for i in range(n) if kind[i] in tix and side[i] == sd]
        cols.append(sp.csr_matrix((np.ones(len(rr)), (rr, [tix[kind[i]] for i in rr])), shape=(n, len(types))))
    GL, GR = cols
    def g(x, G):
        return np.asarray(x @ G)
    nL, nR = np.asarray(GL.sum(0)).ravel(), np.asarray(GR.sum(0)).ravel()
    IPL, IPR = g(left - none, GL), g(right - none, GR)
    COL, COR = g(right - none, GL), g(left - none, GR)
    PUSH = push @ (GL + GR)
    INL, INR = inputs @ GL, inputs @ GR

    def z(x):
        sd = x.std(ddof=1)
        return abs(x.mean()) / (sd / np.sqrt(len(x))) if sd > 0 else (np.inf if x.mean() else 0)

    out = []
    for typ, j in tix.items():
        if not nL[j] or not nR[j]:
            continue
        ipsi_l, ipsi_r, con_l, con_r = IPL[:, j], IPR[:, j], COL[:, j], COR[:, j]
        d_ipsi, d_con = ipsi_l - ipsi_r, con_r - con_l
        big = max(abs(ipsi_l.mean()), abs(ipsi_r.mean()), abs(con_l.mean()), abs(con_r.mean()))
        flag = big >= 5 and (z(d_ipsi) > 3 or z(d_con) > 3)
        out.append(dict(type=typ, nL=int(nL[j]), nR=int(nR[j]),
                        ipsi_L=ipsi_l.mean(), ipsi_R=ipsi_r.mean(), contra_L=con_l.mean(), contra_R=con_r.mean(),
                        z_ipsi=z(d_ipsi), z_contra=z(d_con), flagged=flag,
                        push=float(PUSH[j]), in_L=float(INL[j]), in_R=float(INR[j])))
    df = pd.DataFrame(out)
    df.to_csv(folder / "mirror_match.csv", index=False)
    f = df[df.flagged].sort_values("push", ascending=False)
    pd.set_option("display.width", 250)
    print("DNa02 L/R by arm:", {a: (round(x[:, dl].mean(), 2), round(x[:, dr].mean(), 2))
                                for a, x in (("none", none), ("left", left), ("right", right), ("both", both))})
    print(f"{len(df)} two-sided types, {int(df.flagged.sum())} flagged")
    cols = ["type", "nL", "nR", "ipsi_L", "ipsi_R", "contra_L", "contra_R", "z_ipsi", "z_contra", "push", "in_L", "in_R"]
    print("Flagged, largest push toward left:")
    print(f[cols].head(15).round(1).to_string(index=False))
    print("Flagged, largest push toward right:")
    print(f.sort_values("push")[cols].head(5).round(1).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
