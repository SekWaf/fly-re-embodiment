"""Check MaleCNS type names for the v2 fit targets and build odor -> glomerulus Hz from DoOR."""
import sys, json
from pathlib import Path
sys.path.insert(0, "src")
import numpy as np, pandas as pd
from fly_reembodiment.brain.ratemodel import load_wiring

w = load_wiring("left_orns"); typ = w.table.type.fillna("").astype(str)
FRE = ["AD1a4", "AD1b1", "AD1b2", "AD1c1", "AV4a1", "AV6a1", "PD2a2", "PD2b1", "PV4a7", "PV4b2", "PV5a1", "PV5b1",
       "PV5b2", "PV5c1", "PV5c2", "PV5c3"]
hb = w.table.hemibrain_type.fillna("").astype(str) if "hemibrain_type" in w.table else typ
for f in FRE:
    n = "LH" + f
    exact = sorted(set(typ[typ == n])); pref = sorted(set(typ[typ.str.startswith(n)]))
    hbm = sorted(set(typ[hb.str.startswith(n)]))
    print(n, "exact", len(typ[typ == n]), "prefix types", pref[:6], "via hemibrain", hbm[:6])
for t in ["MBON11", "MBON06", "MBON18", "DNa02", "DNa01"]:
    print(t, int((typ == t).sum()), dict(pd.Series(w.side[(typ == t).to_numpy()]).value_counts()))
print("KC", int((w.table["class"].astype(str) == "Kenyon_Cell").sum()))

DOOR = Path.home() / ".cache/fly-reembodiment/data/door"
odor = pd.read_csv(DOOR / "odor.csv", sep=";")
merged = pd.read_csv(DOOR / "door_response_matrix.csv", sep=";", index_col=0)
mapping = pd.read_csv(DOOR / "door_mappings.csv", sep=";", index_col=0)
ODORS = ["E2-hexenal", "geranyl acetate", "4-methylcyclohexanol", "3-octanol", "isopentyl acetate", "ethyl acetate"]
out = {}
for name in ODORS:
    key = odor.loc[odor.Name == name, "InChIKey"].iloc[0]
    g = {}
    for _, row in mapping.iterrows():
        glom, rec = str(row["code"]), str(row["receptor"])
        if glom in ("nan", "?") or rec not in merged.columns or not (DOOR / f"{rec}.csv").exists():
            continue
        raw = pd.read_csv(DOOR / f"{rec}.csv", sep=";", index_col=0)
        cols = [c for c in raw.columns if c.endswith((".EN", ".WT", ".RR"))]
        if not cols: continue
        rmax = float(np.nanmax(raw[cols].to_numpy(dtype=float)))
        v = merged.at[key, rec] if key in merged.index else np.nan
        if np.isnan(v) or np.isnan(rmax) or v <= 0: continue
        g[glom] = max(g.get(glom, 0.0), round(float(v * rmax), 1))
    out[name] = g
    print(name, len(g), sorted(g.items(), key=lambda x: -x[1])[:6])
json.dump(out, open("runs/rate-fit/odor_glom_hz.json", "w"), indent=1)
