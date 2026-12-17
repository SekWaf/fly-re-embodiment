"""Score the v3 fits (docs/tracks/rate-fit-v3-PLAN.md): held-out H1 verdict + fit quality. Usage: score3.py"""
import json, numpy as np
from pathlib import Path
R = Path("runs/rate-fit/results_v3"); seeds = range(20, 25)
d = {s: json.load(open(R / f"seed{s}.json")) for s in seeds}
def ms(x): return (round(float(np.mean(x)), 2), round(float(np.std(x, ddof=1)), 2))
keys = ["L strong: left minus right", "R strong: left minus right", "EQUAL: left minus right", "L only", "R only"]
out = {"per_seed": {s: d[s]["verdict"] for s in seeds}}
out["n_pass"] = sum(d[s]["verdict"]["pass"] for s in seeds); out["VERDICT"] = "PASS" if out["n_pass"] >= 4 else "FAIL"
out["mean_sd"] = {k: ms([d[s]["verdict"][k] for s in seeds]) for k in keys}
out["input_check"] = {a: {k: d[seeds[0]]["held_out"][a][k] for k in ("ORN sum left", "ORN sum right")} for a in d[seeds[0]]["held_out"]}
out["fit_ray"] = {s: d[s]["fit"]["ray"] for s in seeds}
out["fit_best_total"] = {s: d[s]["log"][-1].get("best_total") for s in seeds}
ol = {}
for s in seeds:
    for row in d[s]["fit"]["olsen"]:
        ol.setdefault(row["cond"], {"target": row["target"], "model": []})["model"] += [row["left"], row["right"]]
out["olsen"] = {k: {"target": v["target"], "model_range": (min(v["model"]), max(v["model"]))} for k, v in ol.items()}
out["dna02_rest"] = {s: d[s]["fit"]["dna02_rest_fit_target_19"] for s in seeds}
out["mbon"] = {s: d[s]["fit"]["mbon"] for s in seeds}
json.dump(out, open(R / "score.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("VERDICT", "n_pass", "mean_sd", "per_seed")}, indent=1))
