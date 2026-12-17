import sys
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
m, p = build(3); kc = np.flatnonzero(load_wiring("left_orns+even").table["class"].fillna("").to_numpy(str) == "Kenyon_Cell")
X = np.stack([p.frame(), p.frame((.04, .04)), p.frame((.135, .135))], 1)
def go(lab):
    net = Batch(m, p, 3)
    for t, n in ((.4, 80), (1.5, 220)):
        r = net.step(X, n - 20) * 0 + net.step(X, 20); d = r[kc] - r[kc][:, :1]
        for j, s in ((1, .04), (2, .135)): q = d[:, j] > 1; print(lab, "at", t, "s vinegar", s, "share responding %.1f%%" % (100 * q.mean()), "median rate of responders %.0f Hz" % (np.median(r[kc][q, j]) if q.any() else 0), flush=True)
for b in "RT":
    for d in SEEDS: m.load_state_dict(weights(b, d)); go(f"{b}{d}")
c = torch.load("runs/brain-audit/out/seed31.mid.ckpt", map_location="cpu", weights_only=False); sd = m.state_dict(); names = [n for n, _ in m.named_parameters() if n != "log_scale"]
with torch.no_grad():
    P = dict(m.named_parameters())
    for n, v in zip(names, c["best_state"]): P[n].copy_(v.cpu())
    P["log_scale"].zero_() if "log_scale" in P else None
go("F31mid")
