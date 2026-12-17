"""Observation (turn-starter-PLAN.md, input check): how far does the wind's SIDE get, for wind from the front side (45), side (90) and rear side (135)? Per cell type: (left minus right cells at +angle) minus the same at -angle, halved; Hz. Clean wind, no heading peak, still. usage: tw_side.py FILE..."""
import sys; LIST = sys.argv[1:]; sys.argv = sys.argv[:1]
import math, common; from common import *
from h_compass import ph, epg, ty, w
m, p = build(4); sd = w.side; kl = w.table["class"].fillna("").to_numpy(str); sc = w.table.superclass.fillna("").to_numpy(str); A = (45, -45, 90, -90, 135, -135); X = np.stack([p.frame((0., 0.), math.radians(a)) for a in A], 1); T = [t for t in np.unique(ty[ty != ""]) if ((ty == t) & (sd == "left")).any() and ((ty == t) & (sd == "right")).any()]; inp = set(ty[np.asarray(p.inputs)]); code = {t: i for i, t in enumerate(T)}; ix = np.array([code.get(t, -1) for t in ty])
def mean(R, s): q = (ix >= 0) & (sd == s); o = np.zeros((len(T), 6)); np.add.at(o, ix[q], R[q]); return o / np.maximum(np.bincount(ix[q], minlength=len(T)), 1)[:, None]
for f in LIST:
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); net = common.Batch(m, p, 6); net.step(np.tile(p.frame()[:, None], (1, 6)), 80); net.step(X, 160); R = net.step(X, 80); d = mean(R, "left") - mean(R, "right"); S = np.stack([(d[:, 2 * i] - d[:, 2 * i + 1]) / 2 for i in range(3)], 1); lab = f.split("/")[-1][:-3]
    gr = np.array([sc[np.flatnonzero(ty == t)[0]] for t in T]); NI = np.array([t not in inp for t in T]); print(lab, "types whose side difference exceeds 2 Hz at 45 / 90 / 135 deg:", {g: (np.abs(S[(gr == g) & NI]) > 2).sum(0).tolist() for g in ("ol_intrinsic", "cb_intrinsic", "descending_neuron", "ascending_neuron", "vnc_intrinsic") if (gr == g).any()})
    for t in ("SAD003", "WPN", "LAL138", "PFNa", "PFNm_a", "PFNp_b", "ER1_a", "ER3a_b", "PFL3", "DNa02", "DNa01", "DNa11", "LAL013"):
        if t in code: print("   ", t, S[code[t]].round(1).tolist(), end="")
    k = np.argsort(-np.abs(S[:, 2]) * NI)[:14]; print("\n    largest at 135:", [(str(T[i]), S[i].round(1).tolist()) for i in k], flush=True)
