"""quiet-relays: how the fitted numbers differ between recorded and never-recorded cell types (reads files only)."""
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); ty = np.array([str(t) for t in w.types]); kl = w.table["class"].fillna("").astype(str).to_numpy(); ti = w.type_index
cls = np.array([""] * len(ty), dtype=object); cls[ti] = kl
pre = lambda *P: np.isin(np.arange(len(ty)), [i for i, t in enumerate(ty) if any(t == q or t.startswith(q + "_") for q in P)])
LH = ["LH" + k for k in "AD1a4 AD1b1 AD1b2 AV4a1 AV6a1 PD2a2 PD2b1 PV4a7 PV4b2 PV5a1 PV5b1 PV5b2 PV5c1 PV5c2 PV5c3".split()]
G = {"relay ALPN": cls == "ALPN", "LHN recorded": pre(*LH), "MBON recorded": pre("MBON18", "MBON11", "MBON06"), "DNa02/01": pre("DNa02", "DNa01"), "wind rec": pre("PFNa", "LAL138", "ER1", "ER3a", "CL249"), "CX": cls == "CX"}
rec = np.zeros(len(ty), bool)
for v in G.values(): rec |= v
brainc = np.array([t.startswith(("SMP", "SIP", "SLP", "LH", "CRE", "LAL", "CL", "AVLP", "PLP", "PVLP", "VES", "SAD", "WED", "IB", "AOTU", "MBON", "FB")) for t in ty])
G["never recorded, central"] = ~rec & brainc
q = lambda x: np.round(np.percentile(x, [10, 50, 90]), 2).tolist()
for s in SEEDS:
    d = torch.load(OUT / f"Q{s}.pt", map_location="cpu", weights_only=True); g, b, o = (d[k].numpy() for k in ("log_gain", "bias", "log_out")); print("Q", s, "scale", float(np.exp(d["log_scale"])))
    for k, v in G.items(): print(f"  {k:26s} n={v.sum():5d} gain {q(np.exp(g[v]))} out {q(np.exp(o[v]))} bias {q(b[v])}")
    for t in ("SMP108", "SMP353", "SMP354", "FB6D", "PFL3"): i = np.flatnonzero(pre(t))[0]; print("   ", t, "gain %.2f out %.2f bias %.2f" % (np.exp(g[i]), np.exp(o[i]), b[i]))
