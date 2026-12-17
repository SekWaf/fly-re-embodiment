"""Wiring-only look: vinegar-weighted receptor -> relay synapses per side, mirror off/on."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, pyarrow as pa
sys.path.insert(0, "src")
from fly_reembodiment.brain import malecns as m

ds = Path(r"runs\brain-feeding\native-controller-pilot\malecns-v1.0")
audit = json.load(open("runs/smell-sides/audit.json"))
vin = {r["type"]: r["acv_response"] for r in audit["vinegar_types"][:12]}
base = m.annotations(ds)
tr = pd.read_feather(m.checked_file(ds, m.TRANSMITTERS), columns=["body", "consensus_nt"])
tr.body = tr.body.astype(str)
signs = tr.set_index("body").consensus_nt.reindex(base.index).map(m.SIGNS).fillna(0).to_numpy(dtype=np.int8)
with pa.memory_map(str(m.checked_file(ds, m.CONNECTIONS)), "r") as h:
    pre0, post0, c0, _ = m._signed_connections(pa.ipc.open_file(h), pd.Index(base.index.astype(np.int64)), signs)
t0, pre0, post0, c0 = (lambda r: (base, *r[:3]))(m.mirror_repair_edges(base, pre0, post0, c0))
t0, pre0, post0, c0, _ = m.mirror_missing_cells(t0, pre0, post0, c0, types=m.MISSING_TWINS)
out = {}
for label in ("off", "on"):
    t, pre, post, c = t0, pre0, post0, c0
    if label == "on":
        t, pre, post, c, _ = m._mirror_left_orns(t, pre, post, c)
    typ = t.type.fillna("").to_numpy(); side = t.side.fillna("").to_numpy(); cls = t["class"].fillna("").to_numpy()
    orn_t = np.array([x[4:] if x.startswith("ORN_") else "" for x in typ])
    w = np.array([vin.get(x, 0.0) for x in orn_t])
    pn_glom = np.array([x.split("_")[0] if (k == "ALPN" and x.split("_")[0] in vin and x.count("_") == 1) else "" for x, k in zip(typ, cls)])
    res = {"pn_cells": {s: int(((pn_glom != "") & (side == s)).sum()) for s in ("left", "right")}}
    sel = (w[pre] > 0) & (pn_glom[post] != "")
    df = pd.DataFrame({"os": side[pre[sel]], "ps": side[post[sel]], "T": orn_t[pre[sel]], "G": pn_glom[post[sel]],
                       "n": c[sel], "wn": c[sel] * w[pre[sel]]})
    res["weighted"] = df.groupby(["os", "ps"]).wn.sum().round(0).to_dict()
    res["matched_glom_weighted"] = df[df["T"] == df["G"]].groupby(["os", "ps"]).wn.sum().round(0).to_dict()
    res["per_type_same_glom"] = df[df["T"] == df["G"]].groupby(["T", "os", "ps"]).n.sum().unstack(["os", "ps"]).fillna(0).astype(int).to_string()
    # all ORN output by side to any target class
    selo = w[pre] > 0
    d2 = pd.DataFrame({"os": side[pre[selo]], "cls": cls[post[selo]], "ps": side[post[selo]], "wn": c[selo] * w[pre[selo]]})
    res["to_class"] = d2.groupby(["os", "cls", "ps"]).wn.sum().round(0).loc[lambda s: s.abs() > 5e4].to_dict()
    # total input onto vinegar PNs by side, from everything, split exc/inh
    selp = pn_glom[post] != ""
    d3 = pd.DataFrame({"ps": side[post[selp]], "exc": c[selp] > 0, "n": c[selp], "pc": cls[pre[selp]]})
    res["pn_input"] = d3.groupby(["ps", "exc"]).n.sum().to_dict()
    res["pn_input_by_class"] = d3.groupby(["ps", "pc"]).n.sum().loc[lambda s: s.abs() > 500].to_dict()
    out[label] = res
for k, v in out.items():
    print("=== mirror", k)
    for kk, vv in v.items():
        print(kk); print(vv if isinstance(vv, str) else json.dumps({str(a): b for a, b in vv.items()}, indent=0))
