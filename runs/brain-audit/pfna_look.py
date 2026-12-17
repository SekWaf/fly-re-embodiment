"""Why do the PFNa cells peak below the recording? Their inputs by type in the whole brain, wind 45 from the left, 8 headings. Recording and wiring only; no turn."""
import sys; ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]
import math, scipy.sparse as sp
from common import *
from h_compass import ph, epg, ty, w
ins = w.table.instance.fillna("").to_numpy(str); sd = w.side; HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]; m, p = build(4); tot = np.asarray(abs(w.W).sum(1)).ravel(); Wn = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W.tocsr(); q = np.flatnonzero((ty == "PFNa") & (sd == "left")); ti = w.type_index
from focus import leg_replay
legs = leg_replay(p, "active-24209-left"); C = [(h, a) for a in (None, 45) for h in HEAD]; b = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a in C], 1).astype(np.float32)
for a_ in ARGS:
    lab, f = a_.split("=", 1); s = torch.load(f, map_location="cpu", weights_only=True); m.load_state_dict(s); net = Batch(m, p, 16, (epg, b)); net.step(np.tile(p.frame()[:, None], (1, 16)), 80); R = 0
    for j in range(60):
        r = net.step(np.stack([p.frame((0., 0.), None if a is None else math.radians(a), leg_hz=dict(zip(p.mech_pos, legs[j + 50]))) for h, a in C], 1))
        if j >= 20: R = R + r / 40
    t0 = ti[q[0]]; g = float(s["log_gain"][t0].exp()) * float(s["log_scale"].exp()); o = np.exp(s["log_out"].double().numpy())[ti]; P = R[q][:, 8:]; none = R[q][:, :8]; k = P.argmax(1)
    print("==", lab, "gain", round(g, 1), "bias", round(float(s["bias"][t0]), 1), "peak per cell", sorted(P.max(1).round(0).tolist()), "peak without wind", sorted(none.max(1).round(0).tolist()))
    for i, c in enumerate(q[:29]):
        print("  ", ins[c], "heads", P[i].round(0).astype(int).tolist(), "synapses", int(tot[c]), end=" | ")
        row = np.asarray(Wn[c].todense()).ravel() * g; kk = int(k[i]); con = row * R[:, 8 + kk] * o; T = np.bincount(ti, con); top = np.argsort(-np.abs(T))[:6]; print([(str(w.types[t]), round(float(T[t]), 1)) for t in top])
