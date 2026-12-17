"""Which cells keep changing after 2 s of constant input? usage: unsettled.py LABEL=FILE ..."""
import sys; ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]
import math, collections
from common import *
from h_compass import ph, epg, ty, w
kl = w.table["class"].fillna("").to_numpy(str); m, p = build(4); X = np.stack([p.frame(), p.frame((.135, .135)), p.frame((.135, .135), math.radians(45)), p.frame((0., 0.), math.radians(60))], 1); b = np.repeat((50 * np.maximum(0, np.cos(ph - .2)))[:, None], 4, 1)
for a in ARGS:
    lab, f = a.split("=", 1); m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True))
    for arm, hold in (("no peak", None), ("peak", (epg, b))):
        net = Batch(m, p, 4, hold); net.step(X, 400); S = np.stack([net.step(X, 4) for _ in range(100)]); sp = S.max(0) - S.min(0); q = sp.max(1) > 5
        print(lab, arm, "cells moving > 5 Hz between 2 and 4 s:", (sp > 5).sum(0).tolist(), "types", collections.Counter(f"{kl[i]}:{ty[i]}" for i in np.flatnonzero(q)).most_common(8), flush=True)
