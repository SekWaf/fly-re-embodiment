"""Wiring-only audit (observation): smell receptor cells per antenna, male (MaleCNS v1.0) vs female (FlyWire v783).

Writes runs/smell-sides/audit.json. No simulation. 2026-12-10.
"""
import json, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, "src")
from fly_reembodiment.orn import type_responses

OUT = Path("runs/smell-sides/audit.json")
resp = type_responses(json.load(open("configs/circuits/orn_responses_acv_v783.json")))
res = {}

M = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0")
a = pd.read_feather(M / "body-annotations-male-cns-v1.0-minconf-0.5.feather").drop_duplicates("bodyId").set_index("bodyId")
o = a[a["type"].fillna("").str.startswith("ORN_")]
w = pd.read_feather(M / "connectome-weights-male-cns-v1.0-minconf-0.5.feather")
w = w[w.body_pre.isin(o.index)].copy()
w["pre_side"] = o.rootSide.reindex(w.body_pre).values
w["type"] = o["type"].reindex(w.body_pre).values
w["post_class"] = a["class"].reindex(w.body_post).values
w["post_side"] = a.somaSide.reindex(w.body_post).values
pn = w[w.post_class.fillna("").str.contains("ALPN") & w.post_side.isin(["L", "R"])]
split = pn.groupby(["pre_side", "post_side"]).weight.sum().unstack(fill_value=0)
syn = w.groupby("body_pre").weight.sum()
male_types = w[w.pre_side.isin(["L", "R"])].groupby(["type", "pre_side"]).weight.sum().unstack(fill_value=0)
male_cells = o[o.rootSide.isin(["L", "R"])].groupby(["type", "rootSide"]).size().unstack(fill_value=0)
res["male"] = {
    "cells_by_side": o.rootSide.value_counts().to_dict(),
    "unsided_status": o[o.rootSide == "unknown"].statusLabel.value_counts().to_dict(),
    "pn_output_split_fraction": split.div(split.sum(1), axis=0).round(3).to_dict(orient="index"),
    "median_output_synapses_per_cell": {s: float(syn.reindex(o.index[o.rootSide == s]).fillna(0).median()) for s in ("L", "R", "unknown")},
    "all_orn_synapses_R_over_L": round(male_types.R.sum() / male_types.L.sum(), 3),
}

D = Path.home() / ".cache/fly-reembodiment/data"
ann = pd.read_csv(D / "flywire_annotations.tsv", sep="\t", dtype=str).set_index("root_id")
fo = ann[ann.cell_type.fillna("").str.startswith("ORN_")]
con = pd.read_parquet(D / "flywire-v783/2025_Connectivity_783.parquet", columns=["Presynaptic_ID", "Connectivity"])
con["Presynaptic_ID"] = con.Presynaptic_ID.astype(str)
fw = con[con.Presynaptic_ID.isin(fo.index)].copy()
fw["side"] = fo.side.reindex(fw.Presynaptic_ID).values
fw["type"] = fo.cell_type.reindex(fw.Presynaptic_ID).values
fem_types = fw[fw.side.isin(["left", "right"])].groupby(["type", "side"]).Connectivity.sum().unstack(fill_value=0)
res["female"] = {"cells_by_side": fo.side.value_counts().to_dict(),
                 "all_orn_synapses_R_over_L": round(fem_types.right.sum() / fem_types.left.sum(), 3)}

def weighted(tab, L, R):
    r = pd.Series([resp.get(t[4:], 0.0) for t in tab.index], index=tab.index)
    return round(float((tab[R] * r).sum() / (tab[L] * r).sum()), 3)
res["male"]["vinegar_weighted_synapses_R_over_L"] = weighted(male_types, "L", "R")
res["female"]["vinegar_weighted_synapses_R_over_L"] = weighted(fem_types, "left", "right")
top = sorted(resp, key=resp.get, reverse=True)
rows = []
for t in top:
    k = "ORN_" + t
    if k in male_types.index and k in fem_types.index and resp[t] > 0:
        rows.append({"type": t, "acv_response": round(resp[t], 1),
                     "male_cells_L": int(male_cells.L.get(k, 0)), "male_cells_R": int(male_cells.R.get(k, 0)),
                     "male_syn_L": int(male_types.L[k]), "male_syn_R": int(male_types.R[k]),
                     "female_syn_L": int(fem_types.left[k]), "female_syn_R": int(fem_types.right[k])})
res["vinegar_types"] = rows
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps({k: v for k, v in res.items() if k != "vinegar_types"}, indent=1))
