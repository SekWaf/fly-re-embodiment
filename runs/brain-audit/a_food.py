"""Plan part A, "is it food?": do the smell relay cells, lateral-horn cells and memory cells answer vinegar differently from other odors, at any strength?
usage: a_food.py FILE:LABEL ...   FILE may hold {} for the seed. Score = correlation of evoked rate patterns with the answer to vinegar at 0.135."""
import sys, json
from common import *
m, p = build(2); typ = p.typ; kl = None
from fly_reembodiment.brain.ratemodel import load_wiring
cl = load_wiring("left_orns+even").table["class"].fillna("").to_numpy(str); G = np.array(p.glom); O = json.load(open("runs/rate-fit/odor_glom_hz.json")); side = p.side
cond = [("rest", p.frame())] + [(f"vinegar {s}", p.frame((s, s))) for s in (.04, .135, .4)]
for n, v in O.items():
    x = p.frame().copy(); x[:len(p.orn)] += np.array([v.get(g, 0.) for g in G]) * np.isin(side[p.orn], ("left", "right")); cond.append((n, np.maximum(x, 0)))
X = np.stack([c[1] for c in cond], 1); names = [c[0] for c in cond]
L = {"smell cells": p.orn, "relay": np.flatnonzero(cl == "ALPN"), "lateral horn": np.flatnonzero(np.char.startswith(typ.astype(str), "LH")), "memory (Kenyon)": np.flatnonzero(cl == "Kenyon_Cell")}
print({k: len(v) for k, v in L.items()}, names); res = {}
for a in sys.argv[1:]:
    f, lab = a.rsplit("=", 1)
    for d in SEEDS:
        if not Path(f.format(d)).exists(): print("missing", f.format(d)); continue
        m.load_state_dict(weights(f, d)); net = Batch(m, p, len(cond)); net.step(np.tile(X[:, :1], (1, len(cond))), 80); net.step(X, 60); r = net.step(X, 20)
        for k, i in L.items():
            e = r[i] - r[i][:, :1]; c = [float(np.corrcoef(e[:, 2], e[:, j])[0, 1]) if e[:, j].std() > 1e-6 and e[:, 2].std() > 1e-6 else float("nan") for j in range(1, len(cond))]
            res[f"{lab}|{d}|{k}"] = dict(corr=dict(zip(names[1:], c)), size=dict(zip(names[1:], np.abs(e[:, 1:]).mean(0).tolist()))); same = min(c[0], c[2]); oth = float(np.nanmax([-9, *c[3:]]))
            print(lab, d, k, "own strengths >=", round(same, 2), "| nearest other", names[4 + int(np.argmax(np.nan_to_num(c[3:], nan=-9)))], round(oth, 2), "| mean change Hz", round(float(np.abs(e[:, 2]).mean()), 2), "OK" if same > oth else "CONFUSED", flush=True)
json.dump(res, open(OUT / f"a_food_{sys.argv[1].rsplit('=',1)[1]}.json", "w"), indent=1)
