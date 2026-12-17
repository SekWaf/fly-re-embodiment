from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
t = load_wiring("left_orns+even").table; print([c for c in t.columns][:60])
for c in ("superclass", "class"):
    if c in t: print(t[c].fillna("").value_counts().head(25).to_string())
for n in ("SMP108", "SMP353", "FB6D", "hDeltaC", "hDeltaB", "LHPV5e1"):
    x = t[t.type.fillna("").astype(str).str.startswith(n)]; print(n, len(x), x[[c for c in ("superclass", "class") if c in t]].drop_duplicates().values.tolist())
