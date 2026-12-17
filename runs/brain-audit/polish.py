"""Built from fit5.py by make: the same whole-brain fit on the same recordings, started from a brain whose memory cells were just repaired, with the smell relay locked as in fit5 and the recorded firing strength of the memory cells added.
usage (card.sh): polish.py SEED IN.pt OUT.pt [STEPS]
fit5 (2026-12-14, docs/tracks/staged-fit-PLAN.md): fit4.py with three changes. (1) The first smell relay comes from relay_fit.py (matched to its
recordings first) and is frozen. (2) Recorded wind responses are fit targets (PFNa, LAL138, ER1, ER3a); all sensory cells are clamped as in walking.
(3) Biases learn faster (0.1). No turning, walking or feeding behaviour is taught. Smell + wind together is never shown: it stays the held-out test.
Usage: fit5.py SEED [STEPS]"""
import sys, json, time, os
from pathlib import Path
sys.path.insert(0, "src")
import numpy as np, torch
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain, Wiring
import scipy.sparse as sp

SEED = int(sys.argv[1]); FIN, FOUT = sys.argv[2:4]; STEPS = int(sys.argv[4]) if len(sys.argv) > 4 else 120
LEAK = 0.1; LR = 0.006; W_OLSEN = 3.0   # v3: smaller steps; antennal-lobe fit weighted 3x (v2 lost it)
OUT = Path("runs/brain-audit/out/polish"); OUT.mkdir(parents=True, exist_ok=True)
torch.manual_seed(SEED); np.random.seed(SEED)
dev = "cuda"
sys.path.insert(0, "runs/rate-fit")
from governor import throttle, MEM_FRACTION
torch.cuda.set_per_process_memory_fraction(MEM_FRACTION)
CHUNK = 12
w = load_wiring("left_orns+even")
typ = w.table.type.fillna("").astype(str).to_numpy(); side = w.side
klass = w.table["class"].fillna("").astype(str).to_numpy()
m = throttle(RateBrain(w, dt=0.005, scale=1.0, pre_gain=True, norm_in=True))
# half brain for conditions that are the same on both sides: each cell stands for itself and its twin
P = w.twin; keep = np.flatnonzero((side == "left") | (P == np.arange(len(P)))); slot = np.full(len(P), -1); slot[keep] = np.arange(len(keep))
slot[P[keep]] = np.arange(len(keep)); assert (slot >= 0).all()
tot = np.asarray(abs(w.W).sum(1)).ravel()
Wn = (sp.diags((1.0 / np.maximum(tot, 1.0)).astype(np.float32)) @ w.W).tocsr()
F = (Wn[keep] @ sp.csr_matrix((np.ones(len(P), np.float32), (np.arange(len(P)), slot)), shape=(len(P), len(keep)))).astype(np.float32).tocsr()
h = throttle(RateBrain(Wiring(w.table.iloc[keep], F, w.type_index[keep], w.types, side[keep]), dt=0.005, scale=1.0, pre_gain=True))
h.log_gain, h.bias, h.log_out, h.log_scale = m.log_gain, m.bias, m.log_out, m.log_scale   # the same numbers, shared
P_t, slot_t = torch.from_numpy(P).to(dev), torch.from_numpy(slot).to(dev)
with torch.no_grad():
    m.log_gain.add_(0.05 * torch.randn_like(m.log_gain))

# --- input cells: ORNs. Spontaneous rates, de Bruyne 2001 (males) via receptor->glomerulus map; else 8 Hz.
SPONT = {"DM1": 9, "VA2": 3, "V": 15, "DL1": 6, "DM4": 5, "DM5": 1, "DM2": 4, "VM5d": 8, "DL5": 14, "DA2": 3,
         "VA6": 9, "DM3": 2, "DC2": 14, "VA5": 6, "VM5v": 11, "VC4": 3}
orn = np.flatnonzero(np.char.startswith(typ.astype(str), "ORN_"))
orn_glom = np.array([t[4:] for t in typ[orn]]); orn_side = side[orn]
sided = np.isin(orn_side, ["left", "right"])
nerve_ = w.table.entryNerve.astype(str).to_numpy()
antennal = (nerve_[orn] == "AN") & (nerve_[w.twin[orn]] == "AN") & sided   # v4: both twins antennal (drops one VA7l pair); palp ORNs (MxLbN) excluded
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
# --- v2 downstream conditions: real odors on both antennae, ORN drive = DoOR merged response x receptor max (Hz)
ODOR_HZ = json.load(open("runs/rate-fit/odor_glom_hz.json"))
def odor_rates(name):
    r = spont.copy()
    for g, hz in ODOR_HZ[name].items():
        r = r + hz * (sided & (orn_glom == g))
    return r
odor_c = {}
for name in ODOR_HZ:
    odor_c[name] = len(conds); conds.append((f"odor {name}", odor_rates(name)))
def of_type(prefix):  # every cell whose type is the name or the name + "_x"
    return torch.from_numpy(np.flatnonzero((typ == prefix) | np.char.startswith(typ.astype(str), prefix + "_"))).to(dev)
# Frechter 2019 (recomputed per type from supplementary files, mean +- between-cell SD): rest, dE2-hexenal, dgeranyl acetate
FRE = {"AD1a4": (0.77, 0.19, 1.50, 1.58, 30.50, 10.17), "AD1b1": (0.50, 0.63, 16.30, 13.60, 12.09, 10.42),
       "AD1b2": (1.22, 2.36, 18.65, 13.10, 5.20, 2.80), "AV4a1": (0.20, 0.19, 4.25, 8.17, 13.75, 11.44),
       "AV6a1": (0.03, 0.05, 8.12, 9.58, 7.73, 7.42), "PD2a2": (1.01, 0.75, 12.06, 6.39, 5.00, 2.24),
       "PD2b1": (0.26, 0.16, 23.40, 21.83, 18.10, 8.95), "PV4a7": (4.27, 2.02, 14.60, 11.08, 1.70, 2.59),
       "PV4b2": (0.51, 0.32, 19.38, 20.59, 3.19, 3.88), "PV5a1": (1.21, 1.47, 10.17, 9.83, 22.00, 10.12),
       "PV5b1": (0.42, 0.40, 17.50, 5.15, 14.75, 4.57), "PV5b2": (0.08, 0.08, 0.00, 0.00, 0.19, 0.55),
       "PV5c1": (0.19, 0.24, 3.31, 5.31, 1.86, 1.76), "PV5c2": (0.14, 0.22, 3.28, 3.77, 5.12, 4.45),
       "PV5c3": (0.13, 0.12, 9.54, 6.72, 2.25, 0.94)}   # AD1c1 has no MaleCNS match: left out
LHI = {k: of_type("LH" + k) for k in FRE}
# Vrontou 2021 (rest -> odor, mean +- SD; odor = 4-MCH / 3-octanol / isopentyl acetate / ethyl acetate interchanged)
MBT = {"MBON18": (1.8, 2.7, 35.1, 19.1), "MBON11": (5.8, 4.9, 63.0, 37.3), "MBON06": (7.9, 7.7, 39.0, 27.5)}
MBI = {k: of_type(k) for k in MBT}
VRO = ["4-methylcyclohexanol", "3-octanol", "isopentyl acetate", "ethyl acetate"]
FICT_A = 30.0
def fict(s):
    return spont + FICT_A * (antennal & (orn_side == s))
fict_c = {}
for s_ in ("left", "right"):
    fict_c[s_] = len(conds); conds.append((f"fictive {s_} {FICT_A:g}", fict(s_)))
# Rayshubskiy 2025 Fig. 6C-D (immobile; DNa02 ipsi ~+14, contra ~+3 pulse mean) and Fig. 5 supp. 2 (DNa01 ~+5 / -5)
RAY = {"DNa02": (14.0, 5.0, 3.0, 4.0), "DNa01": (5.0, 5.0, -5.0, 5.0)}
DNI = {(t, s_): torch.from_numpy(np.flatnonzero((typ == t) & (side == s_))).to(dev) for t in RAY for s_ in ("left", "right")}
kc_idx = torch.from_numpy(np.flatnonzero(klass == "Kenyon_Cell")).to(dev)
dna02 = of_type("DNa02")
# wind from 60 deg left / right, no smell (Okubo 2020 Fig. 8D; Currier 2020 Fig. 1E)
from fly_reembodiment.rate_loop import Ports
import math
PT = Ports(w, 15.0); inp = PT.inputs; assert np.array_equal(inp[:len(orn)], orn) and np.allclose(PT.frame()[:len(orn)], spont)
conds = [(n_, np.concatenate([r_, np.zeros(len(inp) - len(orn))])) for n_, r_ in conds]
wind_c = {}
for s_, a_ in (("left", 60), ("right", -60)):
    wind_c[s_] = len(conds); conds.append((f"wind60 {s_}", np.round(PT.frame((0., 0.), math.radians(a_)), 3).astype(float)))
conds[0] = (conds[0][0], np.round(PT.frame(), 3).astype(float))
WT = {t: {s_: torch.from_numpy(np.flatnonzero(((typ == t) | np.char.startswith(typ.astype(str), t + "_")) & (side == s_))).to(dev) for s_ in ("left", "right")} for t in ("PFNa", "LAL138", "ER1", "ER3a", "CL249")}
B = len(conds)
clamp_idx = torch.from_numpy(inp).to(dev)
clamp_fit = torch.tensor(np.stack([c[1] for c in conds], 1), dtype=torch.float32, device=dev)
pn_rest = [(g, s, torch.from_numpy(pn(g, s)).to(dev)) for g in TYPES for s in ("left", "right") if len(pn(g, s))]
ln_idx = {s: torch.from_numpy(np.flatnonzero((klass == "ALLN") & (side == s))).to(dev) for s in ("left", "right")}
PNI = {(g, s): torch.from_numpy(pn(g, s)).to(dev) for g in list(OLS) + ["DM6"] for s in ("left", "right")}

orn_h = np.flatnonzero(np.isin(inp, keep)); clamp_idx_h = torch.from_numpy(slot[inp[orn_h]]).to(dev)
full_rates = np.zeros((m.n, B), np.float32); full_rates[inp] = np.stack([c[1] for c in conds], 1)
even_c = [j for j in range(B) if np.array_equal(full_rates[P, j], full_rates[:, j])]   # same on both sides: half brain
left_c = [j for j in range(B) if j not in even_c and " left" in conds[j][0]]           # one-sided: run the left one...
right_c = [next(k for k in range(B) if np.array_equal(full_rates[P, k], full_rates[:, j])) for j in left_c]   # ...and reflect it
assert sorted(even_c + left_c + right_c) == list(range(B))
where = torch.tensor(np.argsort(even_c + left_c + right_c), device=dev)

def piece(brain, idx, clamp):
    return brain(torch.zeros(brain.n, clamp.shape[1], device=dev), 80, clamp=(idx, clamp), avg_last=20)[0]

def chunks():   # (brain, clamp index, clamp rates) for every piece of work
    for a in range(0, len(even_c), CHUNK):
        yield "even", h, clamp_idx_h, clamp_fit[torch.from_numpy(orn_h).to(dev)][:, even_c[a:a + CHUNK]]
    for a in range(0, len(left_c), CHUNK):
        yield "left", m, clamp_idx, clamp_fit[:, left_c[a:a + CHUNK]]

def assemble(E, L_):   # all conditions on the whole brain, in the original order
    return torch.cat([E[slot_t], L_, L_[P_t]], 1)[:, where]

def run_parts():
    out = {"even": [], "left": []}
    with torch.no_grad():
        for k, b_, i_, c_ in chunks(): out[k].append(piece(b_, i_, c_))
    return torch.cat(out["even"], 1), torch.cat(out["left"], 1)

def run_full(clamp):   # plain whole-brain run, for the equality check only
    with torch.no_grad():
        return torch.cat([piece(m, clamp_idx, clamp[:, a:a + 8]) for a in range(0, clamp.shape[1], 8)], 1)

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
    reg = 1e-4 * ((m.log_gain * free).pow(2).sum() + (m.log_out * free).pow(2).sum() + (m.bias * free / 10).pow(2).sum())
    lh = []
    for k, (r0, r0sd, d1, d1sd, d2, d2sd) in FRE.items():
        idx = LHI[k]; base = rest[idx].mean()
        lh.append(((base - r0) / max(r0sd, 1.0)) ** 2)
        lh.append(((R[idx, odor_c["E2-hexenal"]].mean() - base - d1) / max(d1sd, 5.0)) ** 2)
        lh.append(((R[idx, odor_c["geranyl acetate"]].mean() - base - d2) / max(d2sd, 5.0)) ** 2)
    mb = []
    for k, (r0, r0sd, r1, r1sd) in MBT.items():
        idx = MBI[k]; base = rest[idx].mean()
        resp = torch.stack([R[idx, odor_c[o]].mean() for o in VRO]).mean()
        mb.append(((base - r0) / max(r0sd, 1.0)) ** 2); mb.append(((resp - r1) / max(r1sd, 5.0)) ** 2)
    kc = rest[kc_idx].mean(); kcl = (torch.relu(kc - 0.5) / 0.4) ** 2
    kd = torch.stack([R[kc_idx, odor_c[o]] - rest[kc_idx] for o in ODOR_HZ], 1)   # Turner 2008: 6 +- 5% of KCs respond per odor
    frac = torch.sigmoid((kd - 1.0) / 0.3).mean(0)
    kcl = kcl + ((torch.relu(0.01 - frac) + torch.relu(frac - 0.11)) / 0.05).pow(2).mean()
    q_ = torch.sigmoid((kd - 1.0) / 0.3); st_ = (q_ * kd).sum(0) / (q_.sum(0) + 1e-3); kcs = 3 * torch.log(st_.clamp(min=.1) / 4.9).pow(2).mean()   # firing strength of answering memory cells, Turner 2008, same term as mem2.py
    dn = ((rest[dna02].mean() - 19.0) / 10.0) ** 2   # Yang 2024: ~19 Hz not walking, range ~8-38, n = 4
    ray = []
    for t, (ip, ipsd, co, cosd) in RAY.items():
        for s_ in ("left", "right"):
            o_ = "right" if s_ == "left" else "left"
            c = fict_c[s_]
            ray.append(((R[DNI[(t, s_)], c].mean() - rest[DNI[(t, s_)]].mean() - ip) / ipsd) ** 2)
            ray.append(((R[DNI[(t, o_)], c].mean() - rest[DNI[(t, o_)]].mean() - co) / cosd) ** 2)
    wi = []
    for t, r0, sd in (("LAL138", 31., 12.6), ("ER1", 4.5, 1.7), ("ER3a", 5.2, 2.7), ("CL249", 6., 2.)):
        wi.append(((torch.stack([rest[WT[t][x]].mean() for x in ("left", "right")]).mean() - r0) / sd) ** 2)
    c = wind_c["left"]; dl = {t: {x: R[WT[t][x], c].mean() - rest[WT[t][x]].mean() for x in ("left", "right")} for t in WT}
    wi += [((dl["LAL138"]["right"] - 20) / 12) ** 2, ((dl["LAL138"]["left"] + 12) / 12) ** 2, ((dl["PFNa"]["left"] - 17) / 6) ** 2, (torch.relu(dl["PFNa"]["right"] - 5) / 6) ** 2]
    for t in ("ER1", "ER3a"): wi += [torch.relu(1 + dl[t]["left"]) ** 2, torch.relu(1 - dl[t]["right"]) ** 2]
    return {"wind": torch.stack(wi).mean(), "olsen": W_OLSEN * torch.stack(lo).mean(), "ray": torch.stack(ray).mean(), "gaudry": torch.stack(lg).mean(), "rest": torch.stack(lr).mean(),
            "lh": torch.stack(lh).mean(), "mbon": torch.stack(mb).mean(), "kc_rest": kcl, "kc_strength": kcs, "dna02_rest": dn,
            "sat": sat, "reg": reg}

# leaky gradient through the rate clamp so silent cells can still be fitted
_clamp = torch.clamp
def leaky_clamp(v, lo, hi):
    return _clamp(v, lo, hi) + LEAK * (v - v.detach())
torch.clamp = leaky_clamp

m.log_scale.requires_grad_(False)   # v2: global strength fixed; per-type gains carry the fit
# --- frozen first relay from relay_fit.py
Z = torch.load(f"runs/brain-audit/out/settled{SEED}.pt", weights_only=False); tid = {t: i for i, t in enumerate(w.types)}; free = torch.ones(len(w.types), device=dev)
al = np.flatnonzero(np.isin(klass, ["ALPN", "ALLN"])); uk = [f"c{min(i, w.twin[i])}" if typ[i] == "" else typ[i] for i in al]
u = {str(k): int(w.type_index[i]) for k, i in zip(uk, al)}; assert set(u) == {str(t) for t in Z["types"]}
with torch.no_grad():
    for j, t in enumerate(Z["types"]):
        i = u[str(t)]; free[i] = 0; m.log_gain[i] = Z["log_gain"][j]; m.log_out[i] = Z["log_out"][j]; m.bias[i] = Z["bias"][j]
    for j, g in enumerate(Z["glom"]):
        i = tid["ORN_" + str(g)]; free[i] = 0; m.log_out[i] = Z["log_out_orn"][j]
    for k, v in torch.load(FIN, map_location=dev, weights_only=True).items(): getattr(m, k).copy_(v)   # the brain that came in, instead of fit5's first guess
mbon_t = torch.from_numpy(np.unique(w.type_index[np.char.startswith(typ.astype(str), "MBON")])).to(dev)   # v7: the memory centre is fitted along with the rest (v6 locked it: brain 32's memory cells then fired twice as hard as recorded); only its output cells' sending strength stays locked
print(json.dumps({"locked types": int((free == 0).sum())}), flush=True)
def adam(lr): return torch.optim.Adam([{"params": [m.log_gain, m.log_out], "lr": lr}, {"params": [m.bias], "lr": 5 * lr}])
opt = adam(LR)
log = []; t0 = time.perf_counter()
best, best_state, lr_now = float("inf"), None, LR
params = [p for p in m.parameters() if p.requires_grad]
# save points (added 2026-12-12 21:20, so a fit can be paused): every 10 steps; nothing in the loop is random, so a resumed fit continues the same path
CKPT, it0 = OUT / f"seed{SEED}.ckpt", 0
if CKPT.exists():
    c = torch.load(CKPT, map_location=dev, weights_only=False); assert c["steps"] == STEPS
    with torch.no_grad():
        for p, s in zip(params, c["params"]): p.copy_(s)
    best, best_state, lr_now, log, it0 = c["best"], c["best_state"], c["lr_now"], c["log"], c["it"]; t0 -= c["s"]
    opt = adam(lr_now); opt.load_state_dict(c["opt"]); del c
    print(json.dumps({"resumed_at": it0}), flush=True)
def save_point(it):
    tmp = CKPT.with_suffix(".tmp")
    torch.save({"it": it, "steps": STEPS, "params": [p.detach().cpu() for p in params], "opt": opt.state_dict(), "best": best, "best_state": best_state,
                "lr_now": lr_now, "log": log, "s": time.perf_counter() - t0}, tmp); os.replace(tmp, CKPT)
for it in range(it0, STEPS):
    if it % 10 == 0 and it > it0: save_point(it)   # state before step it
    opt.zero_grad()
    RE, RL = run_parts(); RE.requires_grad_(True); RL.requires_grad_(True)
    R = assemble(RE, RL)
    if it == 0:
        full = run_full(clamp_fit); print(json.dumps({"max |half-brain shortcut - full run| Hz": float((R - full).abs().max()), "max rate": float(full.max())}), flush=True); del full
    L = losses(R); total = sum(L.values())
    tv = total.item()
    if best_state is not None and (not np.isfinite(tv) or tv > 3 * best):   # blow-up: roll back, halve the step
        with torch.no_grad():
            for p, s in zip(params, best_state): p.copy_(s)
        lr_now *= .6; opt = adam(lr_now)
        log.append({"it": it, "rollback_to": round(best, 4), "lr": lr_now}); print(json.dumps(log[-1]), flush=True)
        continue
    if tv < best:
        best, best_state = tv, [p.detach().clone() for p in params]
    total.backward()   # dL/dR plus the direct parameter terms
    GE, GL, k_ = RE.grad, RL.grad, {"even": 0, "left": 0}
    for k, b_, i_, c_ in chunks():   # then push dL/dR back through the brain, chunk by chunk
        g_ = (GE if k == "even" else GL)[:, k_[k]:k_[k] + c_.shape[1]]; k_[k] += c_.shape[1]
        r = piece(b_, i_, c_); r.backward(g_); del r
    for q in params: q.grad.mul_(free)
    m.log_out.grad[mbon_t] = 0
    torch.clamp = _clamp; torch.nn.utils.clip_grad_norm_(params, 1.0); torch.clamp = leaky_clamp; opt.step()
    if it % 25 == 0 or it == STEPS - 1 or it == 5:
        row = {"it": it, "total": round(total.item(), 4), **{k: round(v.item(), 4) for k, v in L.items()},
               "scale": round(float(torch.exp(m.log_scale)), 5), "max_rate": round(R.max().item(), 1),
               "frac>100": round((R > 100).float().mean().item(), 5), "s": round(time.perf_counter() - t0)}
        log.append(row); print(json.dumps(row), flush=True)
with torch.no_grad():   # keep the best parameters seen (by fit loss only)
    for p, s in zip(params, best_state): p.copy_(s)
log.append({"final": "best", "best_total": round(best, 4)})
torch.clamp = _clamp

# --- report fit quality
with torch.no_grad():
    R = assemble(*run_parts())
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
    fitq["lh"] = {k: {"rest": [round(rest[LHI[k]].mean().item(), 2), v[0]],
                      "dE2hex": [round((R[LHI[k], odor_c["E2-hexenal"]].mean() - rest[LHI[k]].mean()).item(), 1), v[2]],
                      "dGerAc": [round((R[LHI[k], odor_c["geranyl acetate"]].mean() - rest[LHI[k]].mean()).item(), 1), v[4]]}
                  for k, v in FRE.items()}
    fitq["mbon"] = {k: {"rest": [round(rest[MBI[k]].mean().item(), 2), v[0]],
                        "odor": [round(torch.stack([R[MBI[k], odor_c[o]].mean() for o in VRO]).mean().item(), 1), v[2]]}
                    for k, v in MBT.items()}
    fitq["wind60 left"] = {t: {"rest": round(float(rest[torch.cat(list(WT[t].values()))].mean()), 1), **{x: round(float(R[WT[t][x], wind_c["left"]].mean() - rest[WT[t][x]].mean()), 1) for x in ("left", "right")}} for t in WT}
    fitq["kc_rest"] = round(rest[kc_idx].mean().item(), 3)
    fitq["dna02_rest_fit_target_19"] = round(rest[dna02].mean().item(), 2)
    fitq["ray"] = {f"{t} smell {s_}": {f"{t} {x}": round((R[DNI[(t, x)], fict_c[s_]].mean() - rest[DNI[(t, x)]].mean()).item(), 2)
                                       for x in ("left", "right")} for t in RAY for s_ in ("left", "right")}
    fitq["frac_cells_rest_below_0.5"] = round((rest < 0.5).float().mean().item(), 3)

    res = {"seed": SEED, "steps": STEPS, "log": log, "fit": fitq}   # held-out checks: check4.py, after all fits
json.dump(res, open(OUT / f"seed{SEED}.json", "w"), indent=1)
torch.save({k: v.detach().cpu() for k, v in m.state_dict().items() if k in ("log_gain", "bias", "log_scale", "log_out")}, FOUT)
CKPT.unlink(missing_ok=True)   # finished: the save point is no longer needed
print(json.dumps({"fit_best_total": round(best, 4), "gpu_peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2)}))
