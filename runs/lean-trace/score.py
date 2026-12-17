"""Score docs/tracks/lean-trace-PLAN.md (frozen rules)."""
import json
import math
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
RES = HERE / "results" / "hold"
REF = HERE.parent / "mirror-left-orns" / "results" / "hold"
SEEDS = range(61046001, 61046007)
ARMS = ("on", "swapL", "swapR")


def load(arm, odor, seed):
    return json.loads((RES / f"{arm}-{odor}-{seed}.json").read_text())["spikes"]


def ms(xs):
    return {"mean": round(mean(xs), 3), "sd": round(stdev(xs), 3), "n": len(xs)}


out = {"equivalence_on_vs_stage1": all(
    load("on", o, s) == json.loads((REF / f"on-{o}-{s}.json").read_text())["spikes"]
    for o in ("left", "right", "none") for s in SEEDS)}
lam = {}
for arm in ARMS:
    rows = {"lambda": [], "T_left": [], "T_right": [], "same_left": [], "same_right": [],
            "opp_left": [], "opp_right": [], "orn_stim_left": [], "orn_stim_right": [],
            "orn_opp_left": [], "orn_opp_right": [], "dna02_lr_left": [], "dna02_lr_right": []}
    for s in SEEDS:
        none, L, R = (load(arm, o, s) for o in ("none", "left", "right"))
        E = {o: {side: d["PN"][side] - none["PN"][side] for side in ("left", "right")}
             for o, d in (("left", L), ("right", R))}
        tl, tr = sum(E["left"].values()), sum(E["right"].values())
        rows["lambda"].append(math.log((tr + 1) / (tl + 1)))
        rows["T_left"].append(tl); rows["T_right"].append(tr)
        rows["same_left"].append(E["left"]["left"]); rows["opp_left"].append(E["left"]["right"])
        rows["same_right"].append(E["right"]["right"]); rows["opp_right"].append(E["right"]["left"])
        rows["orn_stim_left"].append(L["ORN"]["left"] - none["ORN"]["left"])
        rows["orn_stim_right"].append(R["ORN"]["right"] - none["ORN"]["right"])
        rows["orn_opp_left"].append(L["ORN"]["right"] - none["ORN"]["right"])
        rows["orn_opp_right"].append(R["ORN"]["left"] - none["ORN"]["left"])
        rows["dna02_lr_left"].append(L["DNa02"]["left"] - L["DNa02"]["right"])
        rows["dna02_lr_right"].append(R["DNa02"]["left"] - R["DNa02"]["right"])
    lam[arm] = rows["lambda"]
    sl, sr = mean(rows["orn_stim_left"]), mean(rows["orn_stim_right"])
    check = abs(sl - sr) / max(sl, sr) <= 0.10 and max(
        abs(mean(rows["orn_opp_left"])), abs(mean(rows["orn_opp_right"]))) < 0.01 * min(sl, sr)
    out[arm] = {k: ms(v) for k, v in rows.items()} | {"input_check": check}
for arm in ("swapL", "swapR"):
    d = [a - b for a, b in zip(lam["on"], lam[arm], strict=True)]
    out[arm]["paired_drop"] = ms(d)
    out[arm]["drop_beyond_sd"] = mean(d) > stdev(d)
sw = [out[a] for a in ("swapL", "swapR")]
if not all(a["input_check"] for a in sw):
    verdict = "UNSCORABLE (input check failed)"
elif all(abs(a["lambda"]["mean"]) < 0.2 and a["drop_beyond_sd"] for a in sw):
    verdict = "RECEPTOR WIRING explains the lean"
elif all(a["lambda"]["mean"] > 0.4 for a in sw):
    verdict = "DOWNSTREAM of the receptors"
else:
    verdict = "MIXED / UNRESOLVED"
out["verdict"] = verdict
(HERE / "score.json").write_text(json.dumps(out, indent=1))
print(json.dumps({"verdict": verdict, "equivalence": out["equivalence_on_vs_stage1"],
                  **{a: {"lambda": out[a]["lambda"], "T_left": out[a]["T_left"],
                         "T_right": out[a]["T_right"], "input": out[a]["input_check"]} for a in ARMS}},
                 indent=1))
