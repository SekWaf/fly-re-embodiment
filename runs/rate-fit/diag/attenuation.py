"""Observation (not a test): with fitted seed-0 parameters, where does the one-antenna odor signal shrink on the way to DNa02?"""
import sys, json; sys.path.insert(0, "src")
import numpy as np, torch
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain
w = load_wiring("left_orns"); typ = w.table.type.fillna("").astype(str).to_numpy(); side = w.side
klass = w.table["class"].fillna("").astype(str).to_numpy()
m = RateBrain(w, dt=0.005, scale=0.001); sd = torch.load("runs/rate-fit/results/seed0.pt"); m.load_state_dict(sd, strict=False)
orn = np.flatnonzero(np.char.startswith(typ.astype(str), "ORN_")); osd = side[orn]; sided = np.isin(osd, ["left", "right"])
SP = {"DM1": 9, "VA2": 3, "V": 15, "DL1": 6, "DM4": 5, "DM5": 1, "DM2": 4, "VM5d": 8, "DL5": 14, "DA2": 3, "VA6": 9, "DM3": 2, "DC2": 14, "VA5": 6, "VM5v": 11, "VC4": 3}
sp = np.array([SP.get(t[4:], 8.0) for t in typ[orn]]) * sided
cl = np.stack([sp, sp + 30 * (osd == "left")], 1)
with torch.no_grad():
    R, _ = m(torch.zeros(m.n, 2, device="cuda"), 80, clamp=(torch.from_numpy(orn).cuda(), torch.tensor(cl, dtype=torch.float32, device="cuda")), avg_last=20)
R = R.cpu().numpy(); d = R[:, 1] - R[:, 0]
out = {"rest_DNa02_left": float(R[(typ == "DNa02") & (side == "left"), 0].mean()),
       "frac_cells_rest_below_0.5Hz": float((R[:, 0] < 0.5).mean()), "median_rest": float(np.median(R[:, 0]))}
rows = []
for k in sorted(set(klass)):
    for s in ("left", "right"):
        sel = (klass == k) & (side == s)
        if sel.sum() < 3: continue
        rows.append((k, s, int(sel.sum()), round(float(R[sel, 0].mean()), 2), round(float(np.abs(d[sel]).mean()), 3), round(float(d[sel].max()), 2)))
rows.sort(key=lambda r: -r[4]); out["by_class(name,side,n,rest,mean|delta|,max delta)"] = rows[:30]
W = w.W.tocsr()
tgt = np.flatnonzero((typ == "DNa02") & (side == "left"))
scale = float(np.exp(sd["log_scale"])); gain = float(np.exp(sd["log_gain"][w.type_index[tgt[0]]]))
row = W[tgt[0]]
pre = row.indices; wt = row.data
contrib = wt * d[pre]
order = np.argsort(-np.abs(contrib))[:15]
out["DNa02L_gain_x_scale"] = gain * scale
out["DNa02L_n_inputs"] = int(len(pre)); out["DNa02L_frac_inputs_silent_at_rest"] = float((R[pre, 0] < 0.5).mean())
out["DNa02L_top_input(type,side,w,delta,rest)"] = [(typ[pre[i]], side[pre[i]], float(wt[i]), round(float(d[pre[i]]), 3), round(float(R[pre[i], 0]), 2)) for i in order]
out["DNa02L_total_input_delta_x_gain_scale"] = float(contrib.sum() * gain * scale)
json.dump(out, open("runs/rate-fit/diag/attenuation.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=0, default=str)[:6000])
