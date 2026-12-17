"""Measured chemical per cell type (Wolff et al. 2025 EASI-FISH, fish.json) against the sign our model gives its contacts (MaleCNS consensus prediction). usage: chem_check.py"""
import sys, json, re; sys.path.insert(0, "src")
import numpy as np, pandas as pd
from pathlib import Path
from fly_reembodiment.brain import malecns as M
R = Path("runs/brain-feeding/native-controller-pilot/malecns-v1.0"); R = R if R.exists() else Path("C:/My Projects (AW)/fly-re-embodiment") / R
T = M.annotations(R); tr = pd.read_feather(R / M.TRANSMITTERS); tr.body = tr.body.astype(str); nt = tr.set_index("body").consensus_nt.reindex(T.index).astype(object).fillna("unknown").to_numpy(str); ty = T["type" if "type" in T else "cell_type"].astype(object).fillna("").to_numpy(str)
E = {"ChAT": "acetylcholine", "vGlut": "glutamate", "Gad1": "gaba", "SerT": "serotonin", "ple": "dopamine", "Tdc2": "tyramine"}; F = {}
for r in json.load(open("runs/brain-audit/lit/wolff/fish.json", encoding="utf-8"))[1:]:
    k = re.split(r"[ /(]", r[1].strip())[0].replace("PFNp+m", "PFNp"); F.setdefault(k, set()).update(E[e] for e in E if e in r[3])
ok = bad = part = 0; L = []
for k, s in F.items():
    i = np.array([bool(re.fullmatch(re.escape(k) + r"(_?[a-z]\d?|s)?(\(.*\))?", t)) for t in ty])
    if not i.any() or not s: continue
    have = pd.Series(nt[i]).value_counts(); top = have.index[0]; sign = M.SIGNS.get(top, 0); want = {M.SIGNS.get(x, 0) for x in s}
    if top in s and len(s) == 1: ok += 1
    elif top in s: part += 1; L.append(("second chemical missed", k, dict(have), sorted(s), int(i.sum())))
    else: bad += 1; L.append(("WRONG", k, dict(have), sorted(s), int(i.sum())))
print("types compared", ok + bad + part, "| agree", ok, "| one of two chemicals missed", part, "| wrong or unknown", bad)
for x in sorted(L): print("  ", *x, "| our sign", M.SIGNS.get(max(x[2], key=x[2].get), 0))
