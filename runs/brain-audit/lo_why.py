"""Observation: which half of the ring is turned round? For PFG and hDeltaK: preferred heading of each cell against the heading its own inputs would give it, input type by input type (drive swing in Hz, and angle to the cell's final preference). usage: lo_why.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = sys.argv[:1]
from repair import *
G = st("PFG"); m, p = build(4); H8 = np.arange(8) * np.pi / 4; pk = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h in H8], 1).astype(np.float32); Wn = (sp.diags(1 / np.maximum(tot, 1)) @ w.W.tocsr()).tocsr(); X = contacts()["PFG"][K][:, G].toarray(); u = lambda q: q / np.maximum(abs(q), 1e-9)
Z = np.exp(1j * ph); anat = u(w.W.tocsr()[G][:, epg] @ Z); print("PFG: direct compass contacts", int(abs(w.W.tocsr()[G][:, epg]).sum()), "Delta7 contacts", int(abs(w.W.tocsr()[G][:, st('Delta7')]).sum()), "| hDeltaK: compass", int(abs(w.W.tocsr()[K][:, epg]).sum()), "Delta7", int(abs(w.W.tocsr()[K][:, st('Delta7')]).sum()))
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); net = Batch(m, p, 8, (epg, pk)); net.step(np.tile(p.frame()[:, None], (1, 8)), 80); R = 0; F = np.tile(p.frame((.135, .135))[:, None], (1, 8))
    for j in range(60): r = net.step(F); R = R + r / 40 if j >= 20 else R
    o = np.exp(m.log_out.detach().cpu().numpy())[w.type_index]; g = np.exp(m.log_gain.detach().cpu().numpy())[w.type_index] * float(torch.exp(m.log_scale)); z = lambda a: (a - a.mean(1, keepdims=True)) @ np.exp(1j * H8) / 4
    print(f[-6:-3], "PFG preference minus heading of its direct compass contacts", round(float(np.degrees(np.angle((u(z(R[G])) * np.conj(anat)).mean())))), "deg")
    for nm, c in (("PFG", G), ("hDeltaK", K)):
        pref = u(z(R[c])); L = []
        for t in np.unique(ty[np.unique(Wn[c].indices)]):
            q = np.flatnonzero(ty == t); d = z(g[c][:, None] * (Wn[c][:, q] @ (R[q] * o[q, None]))); v = (d * np.conj(pref)).mean(); L.append((abs(v), t, v))
        print("   ", nm, "heading drive by input type (Hz toward + / against - the cell's own preference):", ", ".join(f"{t} {v.real:+.1f}" for a, t, v in sorted(L, reverse=True)[:9]), flush=True)
    e = u(z(R[st('Delta7')])); 
