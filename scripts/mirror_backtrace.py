"""Observation (saved spike counts of runs/walkmode-mirror + mirrored model graph; no new run): walk back from left
PS059 to the point where mirror symmetry breaks. At each step, for target type T on side s under E_left and its mirror
(T on the other side under mirrored E_right), split the input change into sender types labelled same-side / other-side
relative to the target. Take the sender with the largest gap (E_left contribution minus mirrored contribution); then
report whether the gap comes from the sender's FIRING (sender fires differently) or from the WEIGHT (sender fires alike,
but its synapses onto the target differ). Recurse on firing gaps."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

sys.path.insert(0, "scripts")
from lean_audit_inputs import model_graph  # noqa: E402
from fly_reembodiment.brain import malecns  # noqa: E402

table, pre, post, w = model_graph()
ext, p2, q2, w2, rep = malecns.mirror_antenna_wind_cells(table, pre, post, w)
n = len(ext)
gid = pd.Series(np.arange(n), index=ext.index.astype(str))
kind = ext.type.fillna("").astype(str).to_numpy()
side = np.array([x if x in ("L", "R") else "" for x in malecns._side(ext)])
M = sp.csc_matrix((w2.astype(float), (p2, q2)), shape=(n, n))
rows, C = [], []
for wk in ("w1", "w2"):
    d = json.loads(Path(f"runs/walkmode-mirror/{wk}/trials.json").read_text())
    rows += d["rows"]
    z = np.load(f"runs/walkmode-mirror/{wk}/all_counts.npz")
    C.append(z["counts"])
    ids = z["neuron_ids"].astype(str)
C = np.concatenate(C).astype(float)
arm = np.array([r["arm"] for r in rows])
idx = gid.reindex(ids).to_numpy()
ok = ~np.isnan(idx)
idx = idx[ok].astype(int)
D = {}
for a in ("E_left", "E_right"):
    D[a] = np.zeros(n)
    D[a][idx] = C[arm == a][:, ok].mean(0) - C[arm == "off"][:, ok].mean(0)
flip = {"L": "R", "R": "L", "": ""}


def contrib(T, s, a):
    tc = np.flatnonzero((kind == T) & (side == s))
    wcol = np.asarray(M[:, tc].sum(1)).ravel()
    rel = np.where(side == s, "same", np.where(side == flip[s], "other", "mid"))
    key = pd.Series([f"{k}|{r}" for k, r in zip(kind, rel)])
    c = pd.Series(wcol * D[a]).groupby(key).sum()
    wt = pd.Series(wcol).groupby(key).sum()
    return c, wt, D[a][tc].sum()


FIRE = {a: pd.Series(D[a]).groupby([kind, side]).sum().to_dict() for a in ("E_left", "E_right")}


def fire(T, s, a):
    return FIRE[a].get((T, s), 0.0)


start = sys.argv[1:3] if len(sys.argv) > 2 and sys.argv[1] != "--entry" else ["PS059", "L"]
T, s = start
seen = set()
for step in range(0 if "--entry" in sys.argv else 10):
    cL, wL, rL = contrib(T, s, "E_left")
    cR, wR, rR = contrib(T, flip[s], "E_right")
    gap = cL.sub(cR, fill_value=0)
    keys = [k for k in gap.index if k.split("|")[0] and not k.startswith("JO")]
    top = gap[keys].sort_values(key=np.abs, ascending=False)
    print(f"\n[{step}] {T}_{s} under E_left {rL:+.1f} spikes vs {T}_{flip[s]} under mirrored E_right {rR:+.1f}")
    for k in top.index[:5]:
        ty, rel = k.split("|")
        ss = s if rel == "same" else flip[s]
        print(f"   {k:22s} gap {gap[k]:+8.0f} | contrib EL {cL.get(k, 0):+8.0f} ER {cR.get(k, 0):+8.0f}"
              f" | weight EL-side {wL.get(k, 0):+6.0f} ER-side {wR.get(k, 0):+6.0f}"
              f" | firing {ty}_{ss} EL {fire(ty, ss, 'E_left'):+6.1f}  {ty}_{flip[ss]} ER {fire(ty, flip[ss], 'E_right'):+6.1f}")
    nxt = None
    for k in top.index[:5]:
        ty, rel = k.split("|")
        ss = s if rel == "same" else flip[s]
        fl, fr = fire(ty, ss, "E_left"), fire(ty, flip[ss], "E_right")
        if (ty, ss) not in seen and abs(fl - fr) > 0.5 * max(abs(fl), abs(fr), 1) and abs(fl - fr) > 5:
            nxt = (ty, ss)
            break
    if nxt is None:
        print("   -> stop: top gaps are weight gaps or already visited")
        break
    seen.add((T, s))
    T, s = nxt


def entry_table(types):
    """Per loop cell type: drive from senders that fire alike under both arms (within 30%, |change| > 5 spikes),
    E_left side vs mirrored E_right side. A large ratio means a weight difference from symmetric senders."""
    out = []
    for T in types:
        for s in ("L", "R"):
            cL, wL, rL = contrib(T, s, "E_left")
            cR, wR, rR = contrib(T, flip[s], "E_right")
            for k in set(cL.index) | set(cR.index):
                ty, rel = k.split("|")
                if not ty or ty.startswith("JO"):
                    continue
                ss = s if rel == "same" else flip[s]
                fl, fr = fire(ty, ss, "E_left"), fire(ty, flip[ss], "E_right")
                if max(abs(fl), abs(fr)) > 5 and abs(fl - fr) <= 0.3 * max(abs(fl), abs(fr)):
                    out.append({"target": f"{T}_{s}", "sender": k, "fire EL": round(fl), "fire ER": round(fr),
                                "w EL-side": round(wL.get(k, 0)), "w ER-side": round(wR.get(k, 0)),
                                "drive EL": round(cL.get(k, 0)), "drive ER": round(cR.get(k, 0)),
                                "gap": round(cL.get(k, 0) - cR.get(k, 0))})
    df = pd.DataFrame(out)
    return df.reindex(df.gap.abs().sort_values(ascending=False).index)


if "--entry" in sys.argv:
    pd.set_option("display.width", 220)
    loop = ["PS234", "PS261", "WEDPN16_d", "PS047_a", "PS047_b", "PS196_a", "PS196_b", "PS099_b", "LAL156_a", "PS292",
            "LAL138", "CB3746"]
    print(entry_table(loop).head(25).to_string(index=False))
