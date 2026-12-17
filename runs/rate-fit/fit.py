"""Fit per-type gains/biases of the MaleCNS rate model to antennal-lobe recordings (docs/tracks/rate-fit-PLAN.md),
then run the held-out fictive-odor side test. Usage: fit.py SEED [STEPS]"""
import sys, json, time
from pathlib import Path
sys.path.insert(0, "src")
import numpy as np, torch
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain

SEED = int(sys.argv[1]); STEPS = int(sys.argv[2]) if len(sys.argv) > 2 else 600
OUT = Path("runs/rate-fit/results"); OUT.mkdir(parents=True, exist_ok=True)
torch.manual_seed(SEED); np.random.seed(SEED)
dev = "cuda"
w = load_wiring("left_orns")
typ = w.table.type.fillna("").astype(str).to_numpy(); side = w.side
klass = w.table["class"].fillna("").astype(str).to_numpy()
m = RateBrain(w, dt=0.005, scale=float(sys.argv[3]) if len(sys.argv) > 3 else 0.003)
with torch.no_grad():
    m.log_gain.add_(0.05 * torch.randn_like(m.log_gain))

# --- input cells: ORNs. Spontaneous rates, de Bruyne 2001 (males) via receptor->glomerulus map; else 8 Hz.
SPONT = {"DM1": 9, "VA2": 3, "V": 15, "DL1": 6, "DM4": 5, "DM5": 1, "DM2": 4, "VM5d": 8, "DL5": 14, "DA2": 3,
         "VA6": 9, "DM3": 2, "DC2": 14, "VA5": 6, "VM5v": 11, "VC4": 3}
orn = np.flatnonzero(np.char.startswith(typ.astype(str), "ORN_"))
orn_glom = np.array([t[4:] for t in typ[orn]]); orn_side = side[orn]
sided = np.isin(orn_side, ["left", "right"])
spont = np.array([SPONT.get(g, 8.0) for g in orn_glom]) * sided   # unsided ORNs stay silent, as before
TYPES = sorted(set(orn_glom))

def orn_rates(add=None):
    """add: dict {(glomerulus or '*', side or '*'): Hz}"""
    r = spont.copy()
    for (g, s), hz in (add or {}).items():
        sel = sided & ((orn_glom == g) if g != "*" else True) & ((orn_side == s) if s != "*" else True)
        r = r + hz * sel
    return r

def pn(g, s):
    return np.flatnonzero((klass == "ALPN") & np.char.startswith(typ.astype(str), g + "_") & (side == s))

def olsen(x, rmax, sig, s=0.0):
    return rmax * x**1.5 / (x**1.5 + sig**1.5 + s**1.5)

# --- fit conditions
conds, olsen_t, gaudry_t = [("rest", orn_rates())], [], []
OLS = {"DM1": (144, 44.8), "DM4": (170, 16.3), "DL5": (167, 11.8), "VM7d": (163, 12.4)}
for g, (rmax, sig) in OLS.items():
    for x in (10, 30, 100):
        olsen_t.append((len(conds), g, olsen(x, rmax, sig))); conds.append((f"olsen {g} {x}", orn_rates({(g, "*"): x})))
s_lat = 10.63 / 190 * (30 + 20 * (len(TYPES) - 1))
r = orn_rates({("*", "*"): 20, ("DM4", "*"): 10})  # DM4 evoked 30 = 20 public + 10 private
olsen_t.append((len(conds), "DM4", olsen(30, 170, 16.3, s_lat))); conds.append(("olsen DM4 30 + public 20", r))
for g, ratio in (("DM1", 1.86), ("DM6", 1.47)):
    for x in (30, 100):
        for s in ("left", "right"):
            gaudry_t.append((len(conds), g, s, ratio)); conds.append((f"gaudry {g} {x} {s}", orn_rates({(g, s): x})))
B = len(conds)
clamp_idx = torch.from_numpy(orn).to(dev)
clamp_fit = torch.tensor(np.stack([c[1] for c in conds], 1), dtype=torch.float32, device=dev)
I0 = torch.zeros(m.n, B, device=dev)
pn_rest = [(g, s, torch.from_numpy(pn(g, s)).to(dev)) for g in TYPES for s in ("left", "right") if len(pn(g, s))]
ln_idx = {s: torch.from_numpy(np.flatnonzero((klass == "ALLN") & (side == s))).to(dev) for s in ("left", "right")}
PNI = {(g, s): torch.from_numpy(pn(g, s)).to(dev) for g in list(OLS) + ["DM6"] for s in ("left", "right")}

def losses(R):
    rest = R[:, 0]
    lo = []
    for c, g, tgt in olsen_t:
        for s in ("left", "right"):
            resp = R[PNI[(g, s)], c].mean() - rest[PNI[(g, s)]].mean()
            lo.append(((resp - tgt) / max(tgt, 10.0)) ** 2)
    lg = []
    for c, g, s, ratio in gaudry_t:
        o = "right" if s == "left" else "left"
        ipsi, contra = R[PNI[(g, s)], c].mean(), R[PNI[(g, o)], c].mean()
        lg.append((torch.log((ipsi + 1) / (contra + 1)) - np.log(ratio)) ** 2)
    lr = []
    for g, s, idx in pn_rest:
        v = rest[idx].mean(); lr.append((torch.relu(1 - v) ** 2 + torch.relu(v - 10) ** 2) / 25)
    for s in ("left", "right"):
        v = rest[ln_idx[s]].mean(); lr.append((torch.relu(2 - v) ** 2 + torch.relu(v - 8) ** 2) / 25)
    sat = (torch.relu(R - 100) / 100).pow(2).sum(0).mean() * 0.01
    reg = 1e-4 * (m.log_gain.pow(2).sum() + (m.bias / 10).pow(2).sum())
    return {"olsen": torch.stack(lo).mean(), "gaudry": torch.stack(lg).mean(), "rest": torch.stack(lr).mean(),
            "sat": sat, "reg": reg}

# leaky gradient through the rate clamp so silent cells can still be fitted
_clamp = torch.clamp
def leaky_clamp(v, lo, hi):
    return _clamp(v, lo, hi) + 0.01 * (v - v.detach())
torch.clamp = leaky_clamp

opt = torch.optim.Adam(m.parameters(), lr=0.03)
log = []; t0 = time.perf_counter()
for it in range(STEPS):
    opt.zero_grad()
    R, _ = m(I0, 80, clamp=(clamp_idx, clamp_fit), avg_last=20)
    L = losses(R); total = sum(L.values())
    total.backward(); opt.step()
    if it % 25 == 0 or it == STEPS - 1:
        row = {"it": it, "total": round(total.item(), 4), **{k: round(v.item(), 4) for k, v in L.items()},
               "scale": round(float(torch.exp(m.log_scale)), 5), "max_rate": round(R.max().item(), 1),
               "frac>100": round((R > 100).float().mean().item(), 5), "s": round(time.perf_counter() - t0)}
        log.append(row); print(json.dumps(row), flush=True)
torch.clamp = _clamp

# --- report fit quality
with torch.no_grad():
    R, _ = m(I0, 80, clamp=(clamp_idx, clamp_fit), avg_last=20)
    rest = R[:, 0]
    fitq = {"olsen": [], "gaudry": [], "rest_pn": {}, "rest_ln": {}}
    for c, g, tgt in olsen_t:
        fitq["olsen"].append({"cond": conds[c][0], "target": round(tgt, 1), **{s: round((R[PNI[(g, s)], c].mean() - rest[PNI[(g, s)]].mean()).item(), 1) for s in ("left", "right")}})
    for c, g, s, ratio in gaudry_t:
        o = "right" if s == "left" else "left"
        ipsi, contra = R[PNI[(g, s)], c].mean().item(), R[PNI[(g, o)], c].mean().item()
        fitq["gaudry"].append({"cond": conds[c][0], "target": ratio, "ipsi": round(ipsi, 1), "contra": round(contra, 1), "ratio": round((ipsi + 1) / (contra + 1), 2)})
    for g, s, idx in pn_rest:
        fitq["rest_pn"][f"{g} {s}"] = round(rest[idx].mean().item(), 2)
    for s in ("left", "right"):
        fitq["rest_ln"][s] = round(rest[ln_idx[s]].mean().item(), 2)

    # --- held-out test: fictive odor on one antenna (all sided ORNs +A Hz)
    ho = [("NONE", orn_rates())]
    for A in (10, 30, 60):
        ho += [(f"LEFT {A}", orn_rates({("*", "left"): A})), (f"RIGHT {A}", orn_rates({("*", "right"): A})),
               (f"BOTH {A}", orn_rates({("*", "*"): A}))]
    H, _ = m(torch.zeros(m.n, len(ho), device=dev), 80,
             clamp=(clamp_idx, torch.tensor(np.stack([h[1] for h in ho], 1), dtype=torch.float32, device=dev)), avg_last=20)
    def dn(t, s):
        return torch.from_numpy(np.flatnonzero((typ == t) & (side == s))).to(dev)
    held = {}
    for j, (name, rates) in enumerate(ho):
        held[name] = {"ORN sum left": round(float(rates[orn_side == "left"].sum()), 1),
                      "ORN sum right": round(float(rates[orn_side == "right"].sum()), 1)}
        for t in ("DNa02", "DNa01"):
            for s in ("left", "right"):
                held[name][f"{t} {s}"] = round(H[dn(t, s), j].mean().item(), 2)
    def verdict(A):
        d = {k: {s: held[f"{k} {A}"][f"DNa02 {s}"] - held["NONE"][f"DNa02 {s}"] for s in ("left", "right")} for k in ("LEFT", "RIGHT")}
        ok_l = d["LEFT"]["left"] >= 3 and d["LEFT"]["left"] - d["LEFT"]["right"] >= 3
        ok_r = d["RIGHT"]["right"] >= 3 and d["RIGHT"]["right"] - d["RIGHT"]["left"] >= 3
        return {"dLEFT": {k: round(v, 2) for k, v in d["LEFT"].items()}, "dRIGHT": {k: round(v, 2) for k, v in d["RIGHT"].items()},
                "left_arm_pass": ok_l, "right_arm_pass": ok_r, "pass": ok_l and ok_r}
    res = {"seed": SEED, "steps": STEPS, "log": log, "fit": fitq, "held_out": held,
           "verdict": {A: verdict(A) for A in (10, 30, 60)}}
json.dump(res, open(OUT / f"seed{SEED}.json", "w"), indent=1)
torch.save({k: v.detach().cpu() for k, v in m.state_dict().items() if k in ("log_gain", "bias", "log_scale")}, OUT / f"seed{SEED}.pt")
print(json.dumps({"fit_total": log[-1]["total"]}))  # held-out verdict only in the saved file
