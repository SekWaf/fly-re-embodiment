"""which cells never rest, reached the way the gate reaches them (walking legs first, then held). usage (card.sh): restless.py FILE..."""
import sys; A = sys.argv[1:]; sys.argv = sys.argv[:1]
import math, collections
from common import *
from h_compass import ph, epg, ty, w
from focus import leg_replay
kl = w.table["class"].fillna("").to_numpy(str); sc = w.table["superclass"].fillna("").to_numpy(str) if "superclass" in w.table else kl
m, p = build(4); legs = leg_replay(p, "active-24209-left"); HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]; COND = [(None, 0.), (45, 0.), (-45, 0.), (45, .135)]; FULL = [(h, a, s) for a, s in COND for h in HEAD]; bump = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a, s in FULL], 1).astype(np.float32)
for f in A:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True))
    for walk in (0,):
        net = Batch(m, p, 32, (epg, bump)); net.step(np.tile(p.frame()[:, None], (1, 32)), 80)
        if walk:
            for j in range(60): net.step(np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=dict(zip(p.mech_pos, legs[j + 50]))) for h, a, s in FULL], 1))
        X = np.stack([p.frame((s, s), None if a is None else math.radians(a)) for h, a, s in FULL], 1); net.step(X, 600); S = np.stack([net.step(X, 4) for _ in range(50)]); d = S.max(0) - S.min(0); q = d.max(1) > 5
        i = int(np.argmax(d.max(1))); c = int(np.argmax(d[i])); print("trace, 20 ms apart:", str(ty[i]), S[:, i, c].round(0).astype(int).tolist()); print(f[-12:], "after walking" if walk else "no walking", "restless", int(q.sum()), "conditions", np.flatnonzero((d > 5).any(0)).tolist(), collections.Counter(zip(ty[q].tolist(), kl[q].tolist())).most_common(25), "mean", S.mean(0)[q].mean().round(1) if q.any() else 0, flush=True)
