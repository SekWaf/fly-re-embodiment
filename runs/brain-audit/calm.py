"""After the whole-brain refit: keep the largest share of its change (100, 80, 60, 40, 20, 0%) with which the brain still comes to rest: no cell changing > 5 Hz during 1 s after 2.6 s of constant input, in clean air, wind from 4 directions,
vinegar, and both, from clean air. If none rests, the share with the fewest restless cells (the settling step handles the rest). Looks at no turn and no recording. usage (card.sh): calm.py BEFORE.pt AFTER.pt OUT.pt"""
import sys; A = sys.argv[1:]; sys.argv = sys.argv[:1]
import math
from common import *
from h_compass import ph, epg, ty, w
m, p = build(4); a, b = [torch.load(f, map_location="cpu", weights_only=True) for f in A[:2]]; R = math.radians
X = np.stack([p.frame()] + [p.frame((0., 0.), R(d)) for d in (45, -45, 90, -90)] + [p.frame((.135, .135))] + [p.frame((.135, .135), R(d)) for d in (45, -45)], 1); n = X.shape[1]; best = None
for t in (1., .8, .6, .4, .2, 0.):
    s = {k: a[k] + (b[k] - a[k]) * t for k in a}; m.load_state_dict(s); q = np.zeros(len(ty), bool)
    for hb in (np.full((len(ph), n), .5), np.repeat(50 * np.maximum(0, np.cos(ph - .2))[:, None], n, 1)):
        net = Batch(m, p, n, (epg, hb)); net.step(np.tile(p.frame()[:, None], (1, n)), 80); net.step(X, 520); S = np.stack([net.step(X, 4) for _ in range(50)]); q |= (S.max(0) - S.min(0)).max(1) > 5
    print("share of the refit kept", t, "restless cells", int(q.sum()), sorted(set(ty[q].tolist()))[:8], flush=True)
    if best is None or q.sum() < best[0]: best = (int(q.sum()), t, s)
    if not q.any(): break
torch.save(best[2], A[2]); print("saved with share", best[1], "restless", best[0])
