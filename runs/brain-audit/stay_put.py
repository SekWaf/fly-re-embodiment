"""Observation: our frozen practice brains, vinegar, wind fixed in the world (4 directions), fly set to 8 headings: does the goal peak stay put, as recorded in real flies (Kathman 2026), or move with the heading? usage: stay_put.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = ["s3_swap.py", "", "", "x"]
import re
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
ins = w.table.instance.fillna("").to_numpy(str); col = lambda i: re.search(r"_C(\d+)", ins[i]); pha = lambda i: ((5.5 - 2 * int(col(i)[1])) % 16) * 2 * np.pi / 16
GR = {}
for t in ("hDeltaK", "hDeltaC", "FC2", "PFNa"):
    c = [i for i in np.flatnonzero(np.char.startswith(ty, t) & (kl == "CX")) if col(i)]; GR[t] = (np.array(c, int), np.array([pha(i) for i in c])); print(t, len(c), "cells, columns", sorted({int(col(i)[1]) for i in c}), [ins[i] for i in c[:2]])
wr = lambda a: (a + np.pi) % (2 * np.pi) - np.pi; CO = [(u, h) for u in (0, np.pi / 2, np.pi, -np.pi / 2) for h in H]
hold = (epg, np.stack([50 * np.maximum(0, np.cos(ph - h)) for u, h in CO], 1)); FR = [np.stack([p.frame((.135, .135), wr(u - h), leg_hz=dict(zip(p.mech_pos, legs[j + 50]))) for u, h in CO], 1) for j in range(60)]
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); net = Batch(m, p, 32, hold); net.step(np.tile(p.frame()[:, None], (1, 32)), 80); R = 0
    for j in range(60): r = net.step(FR[j]); R = R + r / 40 if j >= 20 else R
    for t, (c, q) in GR.items():
        if not len(c): continue
        z = (R[c] * np.exp(1j * q)[:, None]).sum(0).reshape(4, 8); T = np.angle(z); h = np.array(H); u = np.array([0, np.pi / 2, np.pi, -np.pi / 2])[:, None]; L = lambda a: float(np.abs(np.exp(1j * a).mean(1)).mean())
        print(f[-6:-3], t, "peak steady when the fly turns (1 = stays put):", round(L(T), 2), "| moves with heading (1 = fully):", round(L(T - h), 2), "| against:", round(L(T + h), 2), "| place minus wind, deg, all:", round(float(np.degrees(np.angle(np.exp(1j * (T - u)).mean())))), "agreement", round(float(abs(np.exp(1j * (T - u)).mean())), 2), "| sharpness", round(float((np.abs(z) / R[c].sum(0).reshape(4, 8)).mean()), 2), "mean Hz", round(float(R[c].mean()), 1), "|| at each fixed heading, over the 4 winds: ignores the wind (1 = fully):", round(float(np.abs(np.exp(1j * T).mean(0)).mean()), 2), "follows the wind:", round(float(np.abs(np.exp(1j * (T - u)).mean(0)).mean()), 2), "opposite:", round(float(np.abs(np.exp(1j * (T + u)).mean(0)).mean()), 2), flush=True)
