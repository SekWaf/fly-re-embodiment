"""Measured firing of six mushroom-body output types (Huang 2024, source data): spontaneous rate (Fig. 1e, n = 20 flies) and change in apple cider vinegar (ED Fig. 4g, n = 12). usage: mb_numbers.py (scipy Python)"""
import json, numpy as np
src = open("runs/brain-audit/nav_numbers.py").read(); exec(src[:src.index("return out") + len("return out")]); D = "runs/brain-audit/lit/trace/huang/"
MAP = {"γ1pedc": "MBON11", "γ2α'1": "MBON12", "α2sc": "MBON18", "α'2": "MBON13", "α3": "MBON14", "α'3m": "MBON17"}; r = Book("m6.xlsx").rows("Panel e"); head = r[1][1:7]; A = np.array([q[1:7] for q in r if q and str(q[0]).startswith("Fly#")], float)
out = {}; rows = Book("m14.xlsx").rows("Panel g"); cur = None; ac = {}
for q in rows:
    if q and str(q[0]).startswith("Odor-induced"): cur = str(q[0]).split("MBON-")[1].split(" ")[0]; ac[cur] = []
    elif q and str(q[0]).startswith("Fly#") and len(q) > 5 and q[5] is not None: ac[cur].append(q[5])
for i, h in enumerate(head):
    k = h.replace("MBON-", "").strip(); v = ac[k]; out[MAP[k]] = dict(compartment=k, rest=A[:, i].mean(), rest_sd=A[:, i].std(ddof=1), n_rest=len(A), acv=float(np.mean(v)), acv_sd=float(np.std(v, ddof=1)), n_acv=len(v))
json.dump(out, open("runs/brain-audit/out/mb_numbers.json", "w"), indent=1, ensure_ascii=True); [print(k, {a: (round(b, 1) if isinstance(b, float) else b) for a, b in v.items() if a != "compartment"}) for k, v in out.items()]
