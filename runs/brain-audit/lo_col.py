"""Observation: in each practice brain, do hDeltaK and PFG cells of the same column prefer the same heading (as the ring needs)? Preference = peak over 8 compass headings in smell; partner = the PFG cells that contact each hDeltaK cell, weighted by contacts. usage: lo_col.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = sys.argv[:1]
from repair import *
G = st("PFG"); m, p = build(4); H8 = np.arange(8) * np.pi / 4; pk = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h in H8], 1).astype(np.float32); X = contacts()["PFG"][K][:, G].toarray(); Y = abs(w.W)[G][:, K].toarray(); comp = np.r_[epg, st("Delta7")]
wr = lambda a: np.degrees((a + np.pi) % (2 * np.pi) - np.pi); cm = lambda z: (round(float(np.degrees(np.angle(z.mean())))), round(float(abs(z.mean())), 2))
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); net = Batch(m, p, 8, (epg, pk)); net.step(np.tile(p.frame()[:, None], (1, 8)), 80); R = 0; F = np.tile(p.frame((.135, .135))[:, None], (1, 8))
    for j in range(60): r = net.step(F); R = R + r / 40 if j >= 20 else R
    z = lambda c: (R[c] - R[c].mean(1, keepdims=True)) @ np.exp(1j * H8); zk, zg = z(K), z(G); u = lambda q: q / np.maximum(abs(q), 1e-9); a = u(zk) * np.conj(u(X @ u(zg))); b = u(zg) * np.conj(u(Y @ u(zk))); hc = np.array([s for s in ty[K]])
    print(f[-6:-3], "hDeltaK minus its PFG partners (deg, agreement):", cm(a[abs(zk) > 2]), "| PFG minus its hDeltaK partners:", cm(b[abs(zg) > 2]), "| cells with a clear peak", int((abs(zk) > 2).sum()), int((abs(zg) > 2).sum()), flush=True)
