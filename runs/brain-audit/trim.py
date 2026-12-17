"""Recipe, last step: cells that never come to rest. A type that no recording covers and whose cells still change by > 5 Hz between 2 and 4 s of constant input gets 10% less input gain, again and again until it rests (at most 15 rounds).
Types with a recording are never touched here. (Brain 34: touch-cell endings in the nerve cord that excite each other; nothing on the food route.) usage (card.sh): trim.py IN.pt OUT.pt"""
import sys; FIN, FOUT = sys.argv[1:3]; sys.argv = sys.argv[:1]
import math
from common import *
from h_compass import ph, epg, ty, w
kl = w.table["class"].fillna("").to_numpy(str); REC = ("LAL138", "PFN", "ER1", "ER3a", "CL249", "hDelta", "PFG", "PFL", "EPG", "DNa0", "MBON", "ORN_", "LHAD", "LHAV", "LHPD", "LHPV"); rec = np.isin(kl, ["ALPN", "ALLN", "Kenyon_Cell"]) | np.array([t.startswith(REC) for t in ty])
m, p = build(4); sd = torch.load(FIN, map_location="cpu", weights_only=True); HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]
C4 = [p.frame(), p.frame((0., 0.), math.radians(45)), p.frame((0., 0.), math.radians(-45)), p.frame((.135, .135), math.radians(45))]; C0 = [p.frame(), p.frame((.135, .135)), p.frame((0., 0.), math.radians(60)), p.frame((.135, .135), math.radians(45))]
X = np.stack([x for x in C4 for h in HEAD] + C0 + [p.frame((0., 0.), math.radians(45)), p.frame((0., 0.), math.radians(90))], 1)   # v9: the same conditions the gate looks at reached the same way, from clean air (v8: one heading, from silence; missed that brain 32's lateral horn keeps swinging after wind comes on)
b = np.stack([50 * np.maximum(0, np.cos(ph - h)) for x in C4 for h in HEAD] + [np.full(len(ph), .5)] * 6, 1); n0 = None; changed = {}
cxq = kl == "CX"   # v10: the fitted centre is left alone as long as cells outside it are moving (v9 weakened it along with them and broke brain 34's fit)
for k in range(16):
    m.load_state_dict(sd); q = np.zeros(len(ty), bool)
    for a in range(0, X.shape[1], 10): net = Batch(m, p, X[:, a:a + 10].shape[1], (epg, b[:, a:a + 10])); net.step(np.tile(p.frame()[:, None], (1, X[:, a:a + 10].shape[1])), 80); net.step(X[:, a:a + 10], 520); S = np.stack([net.step(X[:, a:a + 10], 4) for _ in range(60)]); q |= (S.max(0) - S.min(0)).max(1) > 5
    n0 = int(q.sum()) if n0 is None else n0
    T = np.unique(w.type_index[q & ~rec & ~cxq]) if k < 10 else np.unique(w.type_index[q & ~rec]); T = T if len(T) else np.unique(w.type_index[q & ~rec]); print(k, "moving", int(q.sum()), "with a recording", int((q & rec).sum()), [str(w.types[t]) for t in T][:8], flush=True)
    if not len(T): break
    for t in T: sd["log_gain"][int(t)] += math.log(.9); changed[str(w.types[t])] = changed.get(str(w.types[t]), 0) + 1
torch.save(sd, FOUT); print("settled" if not q.any() else "STILL MOVING", "from", n0, "cells; types changed", changed)
