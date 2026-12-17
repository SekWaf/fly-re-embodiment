"""Look before the repair (no pass rule): what hDeltaK and PFG do in each practice brain, and how big the compass drive onto PFG is. usage: lo_probe.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = sys.argv[:1]
from repair import *
C_ = contacts(); m, p = build(4); print({k: (int(v.sum()), "contacts; cells in", int((v.sum(0) > 0).sum())) for k, v in C_.items()}, "hDeltaK cells", len(K), "known contacts onto them", int(tot[K].sum()), "step", rt.STEP, flush=True)
G = st("PFG"); H = [2 * np.pi * k / 8 for k in range(8)]; comp = np.r_[epg, st("Delta7")]; Wn = sp.diags(1 / np.maximum(tot, 1)) @ w.W.tocsr()
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); n = 16; B = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h in H] * 2, 1).astype(np.float32); net = Repaired(m, p, n, (epg, B)); F = np.stack([p.frame((s, s)) for s in (0., .135) for h in H], 1); net.step(np.tile(p.frame()[:, None], (1, n)), 80); R = 0
    for j in range(60): r = net.step(F); R = R + r / 40 if j >= 20 else R
    o = np.exp(m.log_out.detach().cpu().numpy())[w.type_index]; g = np.exp(m.log_gain.detach().cpu().numpy())[w.type_index] * float(torch.exp(m.log_scale)); v = net.v.cpu().numpy(); amp = lambda a: round(float((a.max(1) - a.min(1)).mean()), 1)
    drive = g[G][:, None] * (Wn[G][:, comp] @ (R[comp] * o[comp, None])); rec = g[G][:, None] * (Wn[G][:, K] @ (R[K] * o[K, None]))
    unit = g[K][:, None] * ((C_["PFG"][K][:, G].toarray() / tot[K][:, None]) @ R[G])
    for s, c in (("clean", slice(0, 8)), ("smell", slice(8, 16))): print(f[-6:-3], s, "hDeltaK Hz", R[K][:, c].mean().round(1), "swing", amp(R[K][:, c]), "inner level", v[K][:, c].mean().round(1), "| PFG Hz", R[G][:, c].mean().round(1), "swing", amp(R[G][:, c]), "| compass drive on PFG swing", amp(drive[:, c]), "hDeltaK drive on PFG swing", amp(rec[:, c]), "| PFG drive on hDeltaK at strength 1: swing", amp(unit[:, c]), "mean", unit[:, c].mean().round(1), "| FB6M, FB5V Hz", R[st("FB6M")][:, c].mean().round(1), R[st("FB5V")][:, c].mean().round(1), flush=True)
