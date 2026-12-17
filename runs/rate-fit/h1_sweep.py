"""OBSERVATION, not a test (post hoc, added 2026-12-12 after reading v3 seeds 20-23): saved fits, held still, vinegar on
both antennae with a left/right difference d = (left - right) / mean, mean strength 0.75. Also the v2 fits (link NOT fitted)
as a comparison. Usage: h1_sweep.py"""
import sys, json
from pathlib import Path
sys.path.insert(0, "src")
import numpy as np, torch
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain
from fly_reembodiment.orn import type_responses
src = open("runs/rate-fit/fit3.py", encoding="utf-8").read()
SPONT = eval(src[src.index("SPONT = {") + 8: src.index("}", src.index("SPONT = {")) + 1])
w = load_wiring("left_orns"); dev = "cuda"
typ = w.table.type.fillna("").astype(str).to_numpy(); side = w.side
orn = np.flatnonzero(np.char.startswith(typ.astype(str), "ORN_"))
g = np.array([t[4:] for t in typ[orn]]); os_ = side[orn]; sided = np.isin(os_, ["left", "right"])
spont = np.array([SPONT.get(x, 8.0) for x in g]) * sided
acv = type_responses(json.load(open("configs/circuits/orn_responses_acv_v783.json")))
pat = np.array([acv.get(x, 0.0) for x in g]) * sided
D = [-2 / 3, -0.4, -0.2, -0.1, -0.05, 0.0, 0.05, 0.1, 0.2, 0.4, 2 / 3]
arms = [spont] + [spont + pat * 0.75 * ((1 + d / 2) * (os_ == "left") + (1 - d / 2) * (os_ == "right")) for d in D]
cl = (torch.from_numpy(orn).to(dev), torch.tensor(np.stack(arms, 1), dtype=torch.float32, device=dev))
idx = {s: torch.from_numpy(np.flatnonzero((typ == "DNa02") & (side == s))).to(dev) for s in ("left", "right")}
sys.path.insert(0, "runs/rate-fit"); from governor import throttle, MEM_FRACTION; torch.cuda.set_per_process_memory_fraction(MEM_FRACTION)
m = throttle(RateBrain(w, dt=0.005, scale=1.0, pre_gain=True, norm_in=True))
out = {"d": D}
for name, seeds in (("results_v3", range(20, 25)), ("results_v2", range(10, 15))):
    out[name] = {}
    for s in seeds:
        miss = m.load_state_dict(torch.load(f"runs/rate-fit/{name}/seed{s}.pt", map_location=dev), strict=False)
        assert not miss.unexpected_keys
        with torch.no_grad():
            H, _ = m(torch.zeros(m.n, len(arms), device=dev), 80, clamp=cl, avg_last=20)
        x = (H[idx["left"]].mean(0) - H[idx["right"]].mean(0)).cpu().numpy(); x = x - x[0]
        out[name][s] = [round(float(v), 4) for v in x[1:]]
        print(name, s, [round(float(v), 2) for v in x[1:]], flush=True)
json.dump(out, open("runs/rate-fit/results_v3/h1_sweep.json", "w"), indent=1)
