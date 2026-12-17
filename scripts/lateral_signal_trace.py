"""Observation (no new runs): which male-map cell types carry the left/right smell difference, and does it reach the
turn cells? Uses saved counts: arena replay (stronger-left vs stronger-right, 4 clips x 8 seeds) and the held-still
left-only vs right-only arms (runs/sensor-fix N1 0.044, N0 0.17).

Per cell: paired difference d = counts(left-stimulus arm) - counts(right-stimulus arm). Per type with members on both
sides: lateral signal = mean over pairs of [sum_left_cells(d) - sum_right_cells(d)] / 2 ("ipsilateral gain"), with its
paired SD. Positive = the side that smells more fires more. t = mean / (SD / sqrt(n)).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import malecns

D = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
t = malecns.annotations(D)
typ = t["flywireType"].fillna(t["type"]).fillna("").astype(str)
side = pd.Series(malecns._side(t), index=t.index)


def load(folders, left_arm, right_arm, key):
    a, b = [], []
    ids = None
    for f in folders:
        z = np.load(Path(f) / "all_counts.npz")
        rows = json.loads((Path(f) / "trials.json").read_text())["rows"]
        ids = z["neuron_ids"].astype(str) if ids is None else ids
        idx = {(key(r), r["arm"]): i for i, r in enumerate(rows)}
        for k, arm in list(idx):
            if arm == left_arm and (k, right_arm) in idx:
                a.append(z["counts"][idx[(k, left_arm)]]); b.append(z["counts"][idx[(k, right_arm)]])
    return ids, np.array(a, float) - np.array(b, float)


def lateral(ids, d, label, show):
    ty = typ.reindex(ids).fillna("").to_numpy(); sd = side.reindex(ids).fillna("na").to_numpy()
    ok = (ty != "") & ((sd == "L") | (sd == "R"))
    codes, names = pd.factorize(ty[ok])
    col = codes * 2 + (sd[ok] == "R")
    agg = np.zeros((d.shape[0], 2 * len(names)))
    np.add.at(agg.T, col, d[:, ok].T)
    Lsum, Rsum = agg[:, 0::2], agg[:, 1::2]
    has = np.zeros((2, len(names)), bool); has[0, codes[sd[ok] == "L"]] = True; has[1, codes[sd[ok] == "R"]] = True
    x = (Lsum - Rsum) / 2
    keep = has.all(0) & x.any(0)
    m, s = x.mean(0), x.std(0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        tt = m / (s / np.sqrt(x.shape[0]))
    df = pd.DataFrame({"ipsi_gain": m, "sd": s, "t": tt}, index=names)[keep]
    print(f"\n== {label}: {d.shape[0]} pairs; {len(df)} bilateral types respond; |t|>3: {(df.t.abs() > 3).sum()}")
    print(df.reindex([n for n in show if n in df.index]).round(2).to_string())
    print("top by t:\n" + df[np.isfinite(df.t)].sort_values("t", key=abs, ascending=False).head(25).round(2).to_string())
    return df


SHOW = ["DM1_lPN", "VA2_adPN", "DM4_vPN", "CB0683", "AL-AST1", "CB0492", "CB0316", "DNae005", "DNa03", "DNa01", "DNa02",
        "PS049", "LHCENT2", "LHPD2a1", "APN2", "APN3", "WPN", "WED004", "PS059", "PS013", "PFL3", "PFL2", "LAL013", "FB2B"]


def main_smell():
    ids, d = load(["runs/arena-replay/worker-1", "runs/arena-replay/worker-2"], "native-stronger-left", "stronger-right",
                  lambda r: (r["clip"], r["seed"]))
    lateral(ids, d, "arena replay (stronger-left minus stronger-right)", SHOW).to_csv("runs/female-lean/male_lateral_replay.csv")
    for name in ("N1", "N0"):
        ids, d = load([f"runs/sensor-fix/{name}"], "left", "right", lambda r: r["seed"])
        lateral(ids, d, f"held-still {name} (left-only minus right-only)", SHOW).to_csv(f"runs/female-lean/male_lateral_{name}.csv")


def main_wind():
    for odor in (0.0, 0.044):
        folders = ["runs/wind-trace/w1", "runs/wind-trace/w2"]
        a, b, ids = [], [], None
        for f in folders:
            z = np.load(Path(f) / "all_counts.npz"); rows = json.loads((Path(f) / "trials.json").read_text())["rows"]
            ids = z["neuron_ids"].astype(str)
            idx = {(r["seed"], r["odor"], r["arm"]): i for i, r in enumerate(rows)}
            for (seed, o, arm), i in idx.items():
                if arm == "left" and o == odor:
                    a.append(z["counts"][i]); b.append(z["counts"][idx[(seed, o, "right")]])
        d = np.array(a, float) - np.array(b, float)
        lateral(ids, d, f"wind 40 Hz, smell {odor:g} (wind-from-left minus wind-from-right)", SHOW).to_csv(
            f"runs/wind-trace/lateral_odor{odor:g}.csv")


if __name__ == "__main__":
    main_wind() if sys.argv[1:] == ["wind"] else main_smell()
