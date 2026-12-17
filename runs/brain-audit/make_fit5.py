"""Builds fit5.py from fit4.py by exact replacements (each must match), so the differences are explicit."""
from pathlib import Path

s = Path("runs/rate-fit/fit4.py").read_text(encoding="utf-8")


def rep(a, b):
    global s
    assert s.count(a) >= 1, a
    s = s.replace(a, b, 1)


rep(s[: s.index("import sys, json")], '''"""fit5 (2026-12-14, docs/tracks/staged-fit-PLAN.md): fit4.py with three changes. (1) The first smell relay comes from relay_fit.py (matched to its
recordings first) and is frozen. (2) Recorded wind responses are fit targets (PFNa, LAL138, ER1, ER3a); all sensory cells are clamped as in walking.
(3) Biases learn faster (0.1). No turning, walking or feeding behaviour is taught. Smell + wind together is never shown: it stays the held-out test.
Usage: fit5.py SEED [STEPS]"""
''')
rep('Path("runs/rate-fit/results_v4")', 'Path("runs/brain-audit/fit5")')
rep('B = len(conds)\n', '''# wind from 60 deg left / right, no smell (Okubo 2020 Fig. 8D; Currier 2020 Fig. 1E)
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
''')
rep('clamp_idx = torch.from_numpy(orn).to(dev)', 'clamp_idx = torch.from_numpy(inp).to(dev)')
rep('orn_h = np.flatnonzero(np.isin(orn, keep)); clamp_idx_h = torch.from_numpy(slot[orn[orn_h]]).to(dev)',
    'orn_h = np.flatnonzero(np.isin(inp, keep)); clamp_idx_h = torch.from_numpy(slot[inp[orn_h]]).to(dev)')
rep('full_rates[orn] = np.stack', 'full_rates[inp] = np.stack')
rep('    return {"olsen": W_OLSEN', '''    wi = []
    for t, r0, sd in (("LAL138", 31., 12.6), ("ER1", 4.5, 1.7), ("ER3a", 5.2, 2.7), ("CL249", 6., 2.)):
        wi.append(((torch.stack([rest[WT[t][x]].mean() for x in ("left", "right")]).mean() - r0) / sd) ** 2)
    c = wind_c["left"]; dl = {t: {x: R[WT[t][x], c].mean() - rest[WT[t][x]].mean() for x in ("left", "right")} for t in WT}
    wi += [((dl["LAL138"]["right"] - 20) / 12) ** 2, ((dl["LAL138"]["left"] + 12) / 12) ** 2, ((dl["PFNa"]["left"] - 17) / 6) ** 2, (torch.relu(dl["PFNa"]["right"] - 5) / 6) ** 2]
    for t in ("ER1", "ER3a"): wi += [torch.relu(1 + dl[t]["left"]) ** 2, torch.relu(1 - dl[t]["right"]) ** 2]
    return {"wind": torch.stack(wi).mean(), "olsen": W_OLSEN''')
rep('opt = torch.optim.Adam([p for p in m.parameters() if p.requires_grad], lr=LR)', '''# --- frozen first relay from relay_fit.py
Z = torch.load(f"runs/brain-audit/out/settled{SEED}.pt", weights_only=False); tid = {t: i for i, t in enumerate(w.types)}; free = torch.ones(len(w.types), device=dev)
al = np.flatnonzero(np.isin(klass, ["ALPN", "ALLN"])); uk = [f"c{min(i, w.twin[i])}" if typ[i] == "" else typ[i] for i in al]
u = {str(k): int(w.type_index[i]) for k, i in zip(uk, al)}; assert set(u) == {str(t) for t in Z["types"]}
with torch.no_grad():
    for j, t in enumerate(Z["types"]):
        i = u[str(t)]; free[i] = 0; m.log_gain[i] = Z["log_gain"][j]; m.log_out[i] = Z["log_out"][j]; m.bias[i] = Z["bias"][j]
    for j, g in enumerate(Z["glom"]):
        i = tid["ORN_" + str(g)]; free[i] = 0; m.log_out[i] = Z["log_out_orn"][j]
    for t, v in (("LAL138", 31.), ("CL249", 6.)): m.bias[tid[t]] = v
    for t in tid:
        if t == "ER1" or t.startswith("ER1_"): m.bias[tid[t]] = 4.5
        if t == "ER3a" or t.startswith("ER3a_"): m.bias[tid[t]] = 5.2
def adam(lr): return torch.optim.Adam([{"params": [m.log_gain, m.log_out], "lr": lr}, {"params": [m.bias], "lr": 5 * lr}])
opt = adam(LR)''')
rep('opt = torch.optim.Adam(params, lr=lr_now); opt.load_state_dict', 'opt = adam(lr_now); opt.load_state_dict')
rep('lr_now /= 2; opt = torch.optim.Adam(params, lr=lr_now)', 'lr_now *= .6; opt = adam(lr_now)')
rep('torch.clamp = _clamp; torch.nn.utils.clip_grad_norm_(params, 1.0)', '''for q in params: q.grad.mul_(free)
    torch.clamp = _clamp; torch.nn.utils.clip_grad_norm_(params, 1.0)''')
rep('reg = 1e-4 * (m.log_gain.pow(2).sum() + m.log_out.pow(2).sum() + (m.bias / 10).pow(2).sum())',
    'reg = 1e-4 * ((m.log_gain * free).pow(2).sum() + (m.log_out * free).pow(2).sum() + (m.bias * free / 10).pow(2).sum())')
rep('    fitq["kc_rest"] =', '''    fitq["wind60 left"] = {t: {"rest": round(float(rest[torch.cat(list(WT[t].values()))].mean()), 1), **{x: round(float(R[WT[t][x], wind_c["left"]].mean() - rest[WT[t][x]].mean()), 1) for x in ("left", "right")}} for t in WT}
    fitq["kc_rest"] =''')
Path("runs/brain-audit/fit5.py").write_text(s, encoding="utf-8", newline="\n")
compile(s, "fit5.py", "exec")
print("fit5.py written")
