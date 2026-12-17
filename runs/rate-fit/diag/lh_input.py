"""Observation: why don't lateral-horn cells respond to odor in the v2 smoke fit? Split their input change into
excitatory and inhibitory parts by presynaptic class. Usage: lh_input.py PARAMS.pt"""
import sys, json; sys.path.insert(0, "src")
import numpy as np, torch
from fly_reembodiment.brain.ratemodel import load_wiring, RateBrain
w = load_wiring("left_orns"); typ = w.table.type.fillna("").astype(str).to_numpy(); side = w.side
klass = w.table["class"].fillna("").astype(str).to_numpy()
m = RateBrain(w, dt=0.005, scale=0.001, pre_gain=True); sd = torch.load(sys.argv[1]); m.load_state_dict(sd, strict=False)
orn = np.flatnonzero(np.char.startswith(typ.astype(str), "ORN_")); og = np.array([t[4:] for t in typ[orn]])
sided = np.isin(side[orn], ["left", "right"])
SP = {"DM1": 9, "VA2": 3, "V": 15, "DL1": 6, "DM4": 5, "DM5": 1, "DM2": 4, "VM5d": 8, "DL5": 14, "DA2": 3, "VA6": 9, "DM3": 2, "DC2": 14, "VA5": 6, "VM5v": 11, "VC4": 3}
sp = np.array([SP.get(g, 8.0) for g in og]) * sided
od = json.load(open("runs/rate-fit/odor_glom_hz.json"))["E2-hexenal"]
ev = sp + np.array([od.get(g, 0.0) for g in og]) * sided
with torch.no_grad():
    R, _ = m(torch.zeros(m.n, 2, device="cuda"), 80, clamp=(torch.from_numpy(orn).cuda(), torch.tensor(np.stack([sp, ev], 1), dtype=torch.float32, device="cuda")), avg_last=20)
R = R.cpu().numpy(); d = R[:, 1] - R[:, 0]
o = np.exp(sd["log_out"].numpy())[w.type_index] if "log_out" in sd else np.ones(len(typ))
scale = float(np.exp(sd["log_scale"]))
print("ALPN mean delta", round(float(d[klass == "ALPN"].mean()), 2), "max", round(float(d[klass == "ALPN"].max()), 1),
      "| PN types with delta>5:", int((d[klass == "ALPN"] > 5).sum()))
W = w.W.tocsr()
for t in ["LHPD2b1", "LHAD1b1", "LHPV5a1", "MBON11"]:
    cells = np.flatnonzero((typ == t) | np.char.startswith(typ.astype(str), t + "_"))
    gain = float(np.exp(sd["log_gain"][w.type_index[cells[0]]]))
    parts = {}
    for c in cells:
        row = W[c]; pre = row.indices; wt = row.data * o[pre]
        for p, x in zip(pre, wt * d[pre]):
            key = (klass[p] or typ[p][:4]) + ("+" if row.data[list(pre).index(p)] > 0 else "-") if False else None
        pos = wt > 0
        for lab, sel in (("exc", pos), ("inh", ~pos)):
            parts.setdefault(lab, 0.0); parts[lab] += float((wt[sel] * d[pre[sel]]).sum()) / len(cells)
        cls = np.array([(klass[p] or "other") for p in pre])
        for k in set(cls):
            s = cls == k; parts.setdefault("by_" + k, 0.0); parts["by_" + k] += float((wt[s] * d[pre[s]]).sum()) / len(cells)
    tot = sum(v for k, v in parts.items() if k in ("exc", "inh"))
    top = sorted([(k, round(v * gain * scale, 2)) for k, v in parts.items() if k.startswith("by_")], key=lambda x: -abs(x[1]))[:5]
    print(t, "n", len(cells), "gain*scale", round(gain * scale, 5), "input delta (Hz-equivalent): exc", round(parts["exc"] * gain * scale, 2),
          "inh", round(parts["inh"] * gain * scale, 2), "net", round(tot * gain * scale, 2), "| rest", round(float(R[cells, 0].mean()), 2), "| by class", top)
