"""Held-out checks H1 (vinegar sides) and H2 (smell + wind) on saved fits; docs/tracks/rate-fit-v4-PLAN.md.
Usage: check4.py v4 | v3   (v3 = the earlier brains on the map as traced, observation only)"""
import json, sys
from pathlib import Path
sys.path[:0] = ["src", "runs/rate-fit"]
import numpy as np, torch
from governor import throttle, MEM_FRACTION
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain
from fly_reembodiment.orn import type_responses
from fly_reembodiment.senses import JO_WIND_ZONES, WindSense
V = sys.argv[1]; SEEDS = {"v4": range(30, 35), "v3": range(20, 25)}[V]
D = Path(f"runs/rate-fit/results_{V}"); dev = "cuda"; torch.cuda.set_per_process_memory_fraction(MEM_FRACTION)
w = load_wiring("left_orns+even" if V == "v4" else "left_orns")
typ = w.table.type.fillna("").astype(str).to_numpy(); side = w.side
SPONT = {"DM1": 9, "VA2": 3, "V": 15, "DL1": 6, "DM4": 5, "DM5": 1, "DM2": 4, "VM5d": 8, "DL5": 14, "DA2": 3,
         "VA6": 9, "DM3": 2, "DC2": 14, "VA5": 6, "VM5v": 11, "VC4": 3}   # as fit3/fit4
orn = np.flatnonzero(np.char.startswith(typ.astype(str), "ORN_")); g = np.array([t[4:] for t in typ[orn]]); os_ = side[orn]
sided = np.isin(os_, ["left", "right"]); spont = np.array([SPONT.get(x, 8.0) for x in g]) * sided
acv = type_responses(json.load(open("configs/circuits/orn_responses_acv_v783.json")))
pat = np.array([acv.get(x, 0.0) for x in g]) * sided
def vin(l, r): return spont + pat * (l * (os_ == "left") + r * (os_ == "right"))
jo = {(z, s): np.flatnonzero(np.isin(typ, JO_WIND_ZONES[z]) & (side == s)) for z in "CE" for s in ("left", "right")}
wind_cells = np.concatenate(list(jo.values())); idx = np.concatenate([orn, wind_cells])
BEAR = {"off": None, "left": 90, "right": -90, "front": 0, "rear": 180}
def wind(where, hz):
    if where == "off" or hz == 0: return np.zeros(len(wind_cells))
    r = WindSense(ids={k: [str(i) for i in v] for k, v in jo.items()}, rate_hz=hz).rates(np.deg2rad(BEAR[where]))
    return np.concatenate([np.full(len(v), r[k]) for k, v in jo.items()])
arms = {"NONE": (0, 0, "off", 0), "L strong": (1, .5, "off", 0), "R strong": (.5, 1, "off", 0), "EQUAL": (.75, .75, "off", 0),
        "L only": (1, 0, "off", 0), "R only": (0, 1, "off", 0)}
for d in (-40, -20, -10, -4, -2, 2, 4, 10, 20, 40): arms[f"d{d:+d}%"] = (.75 * (1 + d / 200), .75 * (1 - d / 200), "off", 0)  # + = left stronger
for hz in (5, 15, 40):
    for where in ("left", "right", "front", "rear"):
        for sm in (0, .75): arms[f"wind {where} {hz} smell {sm:g}"] = (sm, sm, where, hz)
# wind cells are set by the encoder (0 = no wind) in every arm, so smell arms here match each other
X = np.stack([np.concatenate([vin(a[0], a[1]), wind(a[2], a[3])]) for a in arms.values()], 1)
inp = {n: {**{f"ORN {s}": float(X[:len(orn)][os_ == s, j].sum()) for s in ("left", "right")},
           **{f"JO-{z} {s}": float(wind(a[2], a[3])[np.isin(wind_cells, jo[z, s])].sum()) for z, s in jo}} for j, (n, a) in enumerate(arms.items())}
DN = ["DNa02", "DNa01", "MDN", "PS059"]; ids = {(t, s): np.flatnonzero((typ == t) & (side == s)) for t in DN for s in ("left", "right")}
m = throttle(RateBrain(w, dt=0.005, scale=1.0, pre_gain=True, norm_in=True)); c_idx = torch.from_numpy(idx).to(dev)
X = torch.tensor(X, dtype=torch.float32, device=dev); names = list(arms); out = {}
with torch.no_grad():
    for s in SEEDS:
        st = torch.load(D / f"seed{s}.pt", map_location=dev); m.load_state_dict({**m.state_dict(), **st})
        R = torch.cat([m(torch.zeros(m.n, min(8, X.shape[1] - a), device=dev), 80, clamp=(c_idx, X[:, a:a + 8]), avg_last=20)[0] for a in range(0, X.shape[1], 8)], 1).cpu().numpy()
        r = {n: {f"{t} {x}": float(R[i, j].mean()) for (t, x), i in ids.items() if len(i)} for j, n in enumerate(names)}
        L = {n: (r[n]["DNa02 left"] - r["NONE"]["DNa02 left"]) - (r[n]["DNa02 right"] - r["NONE"]["DNa02 right"]) for n in names}
        h1 = L["L strong"] >= 3 and L["R strong"] <= -3
        h2 = L["wind left 15 smell 0.75"] >= 3 and L["wind left 15 smell 0.75"] - L["wind left 15 smell 0"] >= 1
        h2r = -L["wind right 15 smell 0.75"] >= 3 and -L["wind right 15 smell 0.75"] + L["wind right 15 smell 0"] >= 1
        out[s] = {"H1": bool(h1), "H2": bool(h2 and h2r), "lean": L, "rates": r}
f = lambda n: [round(out[s]["lean"][n], 2) for s in SEEDS]
res = {"H1_pass": sum(o["H1"] for o in out.values()), "H2_pass": sum(o["H2"] for o in out.values()),
       "lean_per_fit": {n: f(n) for n in names}, "mean_sd": {n: [round(float(np.mean([out[s]["lean"][n] for s in SEEDS])), 2), round(float(np.std([out[s]["lean"][n] for s in SEEDS], ddof=1)), 2)] for n in names},
       "input": inp, "per_fit": out}
json.dump(res, open(D / "check4.json", "w"), indent=1)
print(json.dumps({k: res[k] for k in ("H1_pass", "H2_pass")})); [print(f"{n:28s}", *res["mean_sd"][n], res["lean_per_fit"][n]) for n in names]
