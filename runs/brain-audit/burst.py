"""Gate v4/v5 extra line: after a burst the memory cells must fall back. Whole brain settled 2 s at rest and at vinegar 0.135; memory cells then +60 for a start; mean over them 1 s later < 5 Hz and within 1 Hz of the unkicked brain.
usage (card.sh): burst.py LABEL=FILE ..."""
import sys; ARGS = sys.argv[1:]; sys.argv = sys.argv[:1]
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); kc = torch.as_tensor(np.flatnonzero(w.table["class"].fillna("").to_numpy(str) == "Kenyon_Cell"), device=DEVICE); m, p = build(4); X = np.stack([p.frame(), p.frame((.135, .135))], 1)
for a in ARGS:
    lab, f = a.split("=", 1); m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); net = Batch(m, p, 2); net.step(X, 400); v0 = net.v.clone(); q = kc.cpu().numpy()
    net.step(X, 160); A = net.step(X, 40)[q].mean(0); net.v = v0.clone(); net.v[kc] += 60; net.step(X, 160); B = net.step(X, 40)[q].mean(0)
    print(lab, "PASS" if (B < 5).all() and (abs(B - A) < 1).all() else "FAIL", "unkicked", A.round(2).tolist(), "1 s after burst", B.round(2).tolist(), flush=True)
