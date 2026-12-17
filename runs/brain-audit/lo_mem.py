"""Not fitted (left-out-connections-PLAN.md): does the ring keep a heading? Smell or clean air; the compass turns +90 or -90 deg after 2 s and stays there 6 s. Rotation gain at 2, 4 and 6 s (the rule is scored at 4 s): 0 = old heading kept, 1 = follows the compass. All 8 starting headings (until 12-16 08:00: 4). Run through with_ring.py. usage: lo_mem.py FILE..."""
import sys, json; LIST = sys.argv[1:]; sys.argv = sys.argv[:1]
import common; from common import *
from h_compass import ph, epg, ty, w
m, p = build(4); H8 = np.arange(8) * np.pi / 4; H = H8; c = {k: np.flatnonzero(np.char.startswith(ty, k)) for k in ("hDeltaK", "PFG", "FC2")}; COL = [(s, h, d) for s in (0., .135) for h in H for d in (1, -1)]; n = len(COL); wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
peak = lambda a: (50 * np.maximum(0, np.cos(ph[:, None] - np.asarray(a)[None]))).astype(np.float32)
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); R = {}
    for s in (0., .135):
        net = common.Batch(m, p, 8, (epg, peak(H8))); net.step(np.tile(p.frame()[:, None], (1, 8)), 80); X = np.tile(p.frame((s, s))[:, None], (1, 8)); net.step(X, 600); R[s] = net.step(X, 80)
    z = {(k, s): (R[s][q] - R[s][q].mean(1, keepdims=True)) @ np.exp(1j * H8) for k, q in c.items() for s in R}; pref = {k: np.angle(z[k, .135]) for k in c}; F = np.stack([p.frame((s, s)) for s, h, d in COL], 1); h0 = np.array([h for s, h, d in COL]); dd = np.array([d for s, h, d in COL]) * np.pi / 2
    vec = lambda r, k: (r[c[k]] - r[c[k]].mean(0)).T @ np.exp(1j * pref[k]) / len(c[k]); net = common.Batch(m, p, n, (epg, peak(h0))); net.step(np.tile(p.frame()[:, None], (1, n)), 80); net.step(F, 320); r0 = net.step(F, 80); o = {}
    net.turn(epg, peak(h0 + dd))
    for t in (2, 4, 6):
        net.step(F, 320); r = net.step(F, 80)
        for k in c:
            g = wrap(np.angle(vec(r, k) * np.conj(vec(r0, k)))) / dd
            for nm, q in (("clean", slice(0, n // 2)), ("smell", slice(n // 2, n))): o.setdefault(f"{k} {nm}", []).append(round(float(g[q].mean()), 2))
    print(f.split("/")[-1], "rotation gain at 2, 4, 6 s:", o, "| swing over headings clean / smell", {k: [round(float(np.ptp(R[s][q], 1).mean()), 1) for s in R] for k, q in c.items()}, "| mean Hz", {k: [round(float(R[s][q].mean()), 1) for s in R] for k, q in c.items()}, flush=True)
