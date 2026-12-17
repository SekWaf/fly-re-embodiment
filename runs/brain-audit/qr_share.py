"""What gain would the measured input-output ratios need? Files only. Model: change in post = gain * out * (share of post's input contacts from pre) * change in pre.
Measured: DM1 relay -> Mz671 type-I lateral-horn cell about 0.1 Hz per Hz (Fisek & Wilson 2014 Fig. 4C, helper's plot reading); Mz671 type I = PD2a1/b1 is an ASSUMED match (named so in later papers, UNVERIFIED here)."""
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").astype(str).to_numpy(); W = w.W.tocsr(); tot = np.asarray(abs(W).sum(1)).ravel(); Z = [torch.load(OUT / f"Q{s}.pt", map_location="cpu", weights_only=True) for s in SEEDS]
pf = lambda *q: np.flatnonzero(np.array([t.startswith(q) for t in ty]))
def share(pre, post): return np.asarray(W[post][:, pre].sum(1)).ravel() / tot[post]
U = np.flatnonzero(np.isin(ty, ["SMP353", "SMP354", "SMP355", "SMP356"]))
for a, pre, b, post in [("DM1 relay", pf("DM1_"), n, pf(n)) for n in ("LHPD2a1", "LHPD2b1", "LHPD2a2", "LHPV5a1", "LHAV6a1")] + [("UpWiN", U, n, pf(n)) for n in ("SMP108", "FB6D", "LHPV5e1", "LHPV10d1")] + [("MBON alpha3", pf("MBON14"), "UpWiN", U), ("SMP108", pf("SMP108"), "its targets, top", None)]:
    if post is None:
        s = np.asarray(W[:, pre].sum(1)).ravel() / np.maximum(tot, 1); i = np.argsort(-s)[:8]; print(a, "->", [(ty[k], round(float(s[k]), 3)) for k in i]); continue
    if not len(post) or not len(pre): print(a, b, "not found", len(pre), len(post)); continue
    s = share(pre, post); g = [float(np.exp(z["log_gain"].numpy()[w.type_index[post]]).mean()) for z in Z]; o = [float(np.exp(z["log_out"].numpy()[w.type_index[pre]]).mean()) for z in Z]
    print(f"{a} ({len(pre)}) -> {b} ({len(post)}): share of its input {s.mean():.4f} (max {s.max():.4f}) | contacts per cell {s.mean() * tot[post].mean():.0f} of {tot[post].mean():.0f} | Hz per Hz in our brains", [round(x * y * float(s.mean()), 3) for x, y in zip(g, o)], "| gain", np.round(g, 2).tolist())
