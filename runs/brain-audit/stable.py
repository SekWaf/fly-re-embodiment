"""Does a brain settle? Rest, vinegar, and vinegar + wind held constant for 3 s; largest change between 0.3-0.4 s (what the fits see) and later. usage: stable.py FILE=LABEL@SEED ... (.ckpt allowed)"""
import sys, math, json
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
m, p = build(3); cl = load_wiring("left_orns+even").table["class"].fillna("").to_numpy(str); typ = p.typ.astype(str)
X = np.stack([p.frame(), p.frame((.135, .135)), p.frame((.135, .135), math.radians(60)), p.frame(None or (0, 0), math.radians(60))], 1); out = {}
K = {"relay": cl == "ALPN", "Kenyon": cl == "Kenyon_Cell", "LH": np.char.startswith(typ, "LH"), "LAL138": typ == "LAL138", "DNa02": typ == "DNa02"}
for a in sys.argv[1:]:
    f, lab = a.rsplit("=", 1)
    if f.endswith(".ckpt"):
        c = torch.load(f, map_location="cpu", weights_only=False); names = [n for n, q in m.named_parameters()]; names = [n for n in names if n != "log_scale"]
        sd = {k: v for k, v in m.state_dict().items() if k in ("log_gain", "bias", "log_scale", "log_out")}; assert len(names) == len(c["best_state"]), (names, len(c["best_state"]))
        for n, v in zip(names, c["best_state"]): assert sd[n].shape == v.shape; sd[n] = v.cpu()
        sd["log_scale"] = torch.zeros_like(sd["log_scale"]); m.load_state_dict(sd, strict=False); print(lab, "save at step", c["it"], "best", round(c["best"], 3))
    else: m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True))
    net = Batch(m, p, 4); r = {}
    for t in range(1, 31):
        q = net.step(X, 20)
        if t in (4, 10, 20, 30): r[t] = q
    d = np.abs(r[30] - r[4]); out[lab] = {}
    print(lab, "cells changed > 5 Hz from 0.4 s to 3 s, per condition:", (d > 5).sum(0).tolist(), "still moving 2-3 s:", (np.abs(r[30] - r[20]) > 5).sum(0).tolist())
    for k, i in K.items(): print("   ", k, "mean Hz at .4/1/2/3 s  rest", [round(float(r[t][i, 0].mean()), 2) for t in r], "vinegar", [round(float(r[t][i, 1].mean()), 2) for t in r], "v+wind", [round(float(r[t][i, 2].mean()), 2) for t in r], flush=True)
