"""APL is a non-spiking, graded cell (one per side), but the model caps every cell at 200 Hz, so in a burst the memory cells' only brake runs out and they lock on.
Same cell in other units: gain and bias / K, sending strength x K. Below the cap the brain is mathematically unchanged; the brake's ceiling is K times higher. usage (card.sh): apl_room.py IN.pt OUT.pt K   (OUT '-' = only test)"""
import sys; A = sys.argv[1:]; sys.argv = sys.argv[:1]
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").to_numpy(str); kcn = np.flatnonzero(w.table["class"].fillna("").to_numpy(str) == "Kenyon_Cell"); kc = torch.as_tensor(kcn, device=DEVICE); m, p = build(4); X = np.stack([p.frame(), p.frame((.135, .135)), p.frame((.135, 0.))], 1)
def scaled(sd, k):
    s = {a: b.clone() for a, b in sd.items()}; t = int(w.type_index[np.flatnonzero(ty == "APL")[0]]); s["log_gain"][t] -= np.log(k); s["bias"][t] /= k; s["log_out"][t] += np.log(k); return s
sd = torch.load(A[0], map_location="cpu", weights_only=True); ref = None
for k in ([float(x) for x in A[2].split(",")]):
    s = scaled(sd, k); m.load_state_dict(s); net = Batch(m, p, 3); net.step(X, 400); v0 = net.v.clone(); net.step(X, 160); N = net.step(X, 40); ref = N if ref is None else ref
    net.v = v0.clone(); net.v[kc] += 60; b1 = net.step(X, 10); net.step(X, 150); B = net.step(X, 40); ap = ty == "APL"
    print("K", k, "memory cells normal", N[kcn].mean(0).round(2).tolist(), "1 s after burst", B[kcn].mean(0).round(2).tolist(), "| APL normal", N[ap].mean(0).round(1).tolist(), "after burst", B[ap].mean(0).round(1).tolist(), "| largest change of any other cell, normal:", round(float(np.abs(N - ref)[~ap].max()), 2), flush=True)
if A[1] != "-": torch.save(s, A[1]); print("saved", A[1])
