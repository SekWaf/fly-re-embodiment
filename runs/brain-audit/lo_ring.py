"""Scan of the ring strength (left-out-connections-PLAN.md part B, deviation 2). Smell on for 4 s; after 2 s the compass heading jumps +90 or -90 deg. Rotation gain of the hDeltaK and PFG peak: 0 = keeps the old heading, 1 = follows the compass.
usage: lo_ring.py BACK [shuffle] FILE..."""
import sys, json; SH = "shuffle" in sys.argv; BK = float(sys.argv[1]); LIST = [a for a in sys.argv[2:] if a != "shuffle"]; sys.argv = sys.argv[:1]
from repair import *
G = st("PFG"); m, p = build(4); H8 = np.arange(8) * np.pi / 4; S = (0, 1, 2, 4, 8, 16); B2 = (BK,); H = (0, np.pi / 2, np.pi, -np.pi / 2); COL = [(s, b, h, d) for b in B2 for s in S for h in H for d in (1, -1)]; n = len(COL)
peak = lambda a: (50 * np.maximum(0, np.cos(ph[:, None] - np.asarray(a)[None]))).astype(np.float32); Wn = sp.diags(1 / np.maximum(tot, 1)) @ w.W.tocsr(); KG = torch.as_tensor(Wn[G][:, K].toarray(), dtype=torch.float32, device=DEVICE); Gt = torch.as_tensor(G, device=DEVICE)
class Ring(Repaired):
    def __init__(self, *a, strength=None, back=None, **k): super().__init__(*a, **k); self.s = torch.as_tensor(strength, dtype=torch.float32, device=DEVICE); self.b = torch.as_tensor(back, dtype=torch.float32, device=DEVICE)
    def hook(self, x):
        y = self.base(x); r = x[self.pt] / self.o; h = rt.STEP / 5
        for _ in range(5): self.du = self.du + h * (-(A_ + B_) * self.du + A_ * B_ * (r - self.u)); self.u = self.u + h * self.du
        return y.index_add(0, self.kt, (self.Y @ self.u) * self.s).index_add(0, Gt, (KG @ x[self.kt]) * (self.b - 1))
wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi; res = {}
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); lab = f[-6:-3]; net = Repaired(m, p, 8, (epg, peak(H8))); net.step(np.tile(p.frame()[:, None], (1, 8)), 80); R = 0; F = np.tile(p.frame((.135, .135))[:, None], (1, 8))
    for j in range(60): r = net.step(F); R = R + r / 40 if j >= 20 else R
    ok = {k: R[c].max(1) - R[c].min(1) > 2 for k, c in (("K", K), ("G", G))}; pref = {k: np.angle((R[c] - R[c].mean(1, keepdims=True)) @ np.exp(1j * H8)) for k, c in (("K", K), ("G", G))}
    ang = lambda r, k: (lambda c, o: np.angle((r[c][o] - r[c][o].mean(0)).T @ np.exp(1j * pref[k][o])))({"K": K, "G": G}[k], ok[k])
    h0 = np.array([c[2] for c in COL]); d = np.array([c[3] for c in COL]) * np.pi / 2; hold = [epg, peak(h0)]; net = Ring(m, p, n, hold, k={"PFG": 1.}, shuffle=0 if SH else None, strength=[c[0] for c in COL], back=[c[1] for c in COL]); net.step(np.tile(p.frame()[:, None], (1, n)), 80); F = np.tile(p.frame((.135, .135))[:, None], (1, n)); A = {}
    for j in range(200):
        if j == 100: net.hold = [epg, peak(h0 + d)]; A["before"] = {k: ang(acc, k) for k in "KG"}
        r = net.step(F)
        if j % 100 == 80: acc = 0
        if j % 100 >= 80: acc = acc + r / 20
    A["after"] = {k: ang(acc, k) for k in "KG"}; gain = {k: wrap(A["after"][k] - A["before"][k]) / d for k in "KG"}; err = {k: np.abs(np.degrees(wrap(A["before"][k] - h0))) for k in "KG"}; tm = np.zeros((len(w.types), n)); np.add.at(tm, w.type_index, acc); tm /= np.bincount(w.type_index)[:, None]; out = []
    for i in range(0, n, 8):
        q = slice(i, i + 8); out.append(dict(strength=COL[i][0], back=COL[i][1], gain_hDK=round(float(gain["K"][q].mean()), 2), sd=round(float(gain["K"][q].std(ddof=1)), 2), gain_PFG=round(float(gain["G"][q].mean()), 2), err_hDK=round(float(err["K"][q].mean())), hDK=round(float(acc[K][:, q].mean()), 1), PFG=round(float(acc[G][:, q].mean()), 1), hDK_max=round(float(acc[K][:, q].max()), 0), types_over_100=int((tm[:, q].mean(1) > 100).sum()), types_moved_10=int((np.abs(tm[:, q].mean(1) - tm[:, i % 48 * 0:8].mean(1)) > 10).sum())))
        print(lab, out[-1], flush=True)
    res[lab] = out; (OUT / f"lo_ring_{BK}{'_shuf' if SH else ''}.json").write_text(json.dumps(res))
