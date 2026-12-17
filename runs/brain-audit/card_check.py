"""Does the card give the same rates as the processor? One brain, rest / vinegar / vinegar + wind, 1 s. usage: card_check.py save|compare"""
import sys, math, time
from common import *
m, p = build(4); m.load_state_dict(torch.load("runs/brain-audit/fit5/seed31.pt", map_location="cpu", weights_only=True)); X = np.stack([p.frame(), p.frame((.135, .135)), p.frame((.135, .135), math.radians(45)), p.frame((0., 0.), math.radians(-90))] * 12, 1)
net = Batch(m, p, 48); t0 = time.time(); r = [net.step(X, 4) for _ in range(50)][-1]; print(DEVICE, round(time.time() - t0, 1), "s for 1 s of 48 brains")
f = OUT / "card_check.npy"
if sys.argv[1] == "save": np.save(f, r)
else: d = np.abs(r - np.load(f)); print("largest difference Hz", d.max(), "cells > 0.1 Hz", int((d > .1).sum()))
