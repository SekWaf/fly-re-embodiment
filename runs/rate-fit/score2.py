"""Usage: score2.py RESULTS_DIR 10,11,12,13,14. Aggregate the planned fits: fit quality and held-out verdict; picture for the owner."""
import sys, json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
R = Path(sys.argv[1]); seeds = [int(x) for x in sys.argv[2].split(",")]
d = {s: json.load(open(R / f"seed{s}.json")) for s in seeds}
out = {"per_seed": {}, "olsen": {}, "gaudry": {}}
for s in seeds:
    v = d[s]["verdict"]
    out["per_seed"][s] = {A: {"dLEFT": v[A]["dLEFT"], "dRIGHT": v[A]["dRIGHT"], "pass": v[A]["pass"]} for A in v}
    out["per_seed"][s]["final_fit_loss"] = d[s]["log"][-1]
    out["per_seed"][s]["rest_DNa02"] = {k: d[s]["held_out"]["NONE"][k] for k in ("DNa02 left", "DNa02 right", "DNa01 left", "DNa01 right")}
npass = sum(out["per_seed"][s]["30"]["pass"] for s in seeds)
out["n_pass_A30"] = npass; out["VERDICT"] = "PASS" if npass >= 4 else "FAIL"
for A in ("10", "30", "60"):
    out[f"n_pass_A{A}"] = sum(out["per_seed"][s][A]["pass"] for s in seeds)
    for arm in ("dLEFT", "dRIGHT"):
        for side in ("left", "right"):
            x = [out["per_seed"][s][A][arm][side] for s in seeds]
            out.setdefault("mean_sd", {})[f"A{A} {arm} DNa02 {side}"] = (round(np.mean(x), 2), round(np.std(x, ddof=1), 2))
for i, row in enumerate(d[seeds[0]]["fit"]["olsen"]):
    out["olsen"][row["cond"]] = {"target": row["target"], **{side: (round(np.mean([d[s]["fit"]["olsen"][i][side] for s in seeds]), 1), round(np.std([d[s]["fit"]["olsen"][i][side] for s in seeds], ddof=1), 1)) for side in ("left", "right")}}
for i, row in enumerate(d[seeds[0]]["fit"]["gaudry"]):
    x = [d[s]["fit"]["gaudry"][i]["ratio"] for s in seeds]
    out["gaudry"][row["cond"]] = {"target": row["target"], "ratio": (round(np.mean(x), 2), round(np.std(x, ddof=1), 2))}
json.dump(out, open(R / "score.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("VERDICT", "n_pass_A30", "n_pass_A10", "n_pass_A60", "mean_sd")}, indent=1))
