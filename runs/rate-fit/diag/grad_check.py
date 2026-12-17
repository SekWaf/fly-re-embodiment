"""Observation: gradient of each v2 loss term w.r.t. the gain of a few target types (seed-94 smoke parameters).
Runs fit2.py's setup with STEPS=0 by importing it as a module is messy; instead exec its top part."""
import sys, re
src = open("runs/rate-fit/fit2.py", encoding="utf-8").read()
setup = src.split("opt = torch.optim.Adam")[0]
sys.argv = ["fit2.py", "93", "0", "0.001"]
exec(compile(setup, "fit2_setup", "exec"))
sd = torch.load("runs/rate-fit/results_v2/seed94.pt"); m.load_state_dict(sd, strict=False)
R, _ = m(I0, 80, clamp=(clamp_idx, clamp_fit), avg_last=20)
L = losses(R)
names = ["LHPD2b1", "LHPV5a1", "LHAD1b1_b", "MBON11"]
tid = {n: int(w.type_index[np.flatnonzero(typ == n)[0]]) for n in names}
for k, v in L.items():
    if not v.requires_grad: continue
    g = torch.autograd.grad(v, [m.log_gain, m.log_out, m.bias, m.log_scale], retain_graph=True, allow_unused=True)
    row = {n: (round(float(g[0][tid[n]]), 6), round(float(g[2][tid[n]]), 6)) for n in names}
    print(k, round(v.item(), 4), "dlog_scale", round(float(g[3]), 4), "(dgain, dbias) per type", row)
