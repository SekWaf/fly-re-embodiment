from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); t = w.table; ty = t.type.fillna("").to_numpy(str)
names = sorted({x for x in ty if x.startswith("MBON")} | {x for x in ty if x.startswith(("LHAD1b2", "FB5V", "FB6M"))}); K = {q: np.load(OUT / f"sw_{q}.npz")["A"].astype(np.float32) for q in ("Q31", "Q32", "Q33", "Q34")}; keep = np.load(OUT / "sw_Q31.npz")["keep"]; tk = ty[keep]
Z = [torch.load(OUT / f"Q{s}.pt", map_location="cpu", weights_only=True) for s in SEEDS]; kc = np.char.startswith(ty, "KC"); tot = np.asarray(abs(w.W).sum(1)).ravel()
print("type cells | clean Hz | smell change | bias | gain | share of input from KC | syn", [c for c in t.columns if "syn" in c.lower()][:3])
for n in names:
    g = tk == n; c = np.flatnonzero(ty == n); i = w.type_index[c[0]]
    print(f"{n:16s} {g.sum():3d}", np.round([K[q][0, 1][g].mean() for q in K], 1).tolist(), np.round([(K[q][1, 1][g] - K[q][0, 1][g]).mean() for q in K], 1).tolist(), [round(float(z["bias"][i]), 1) for z in Z], [round(float(z["log_gain"][i].exp()), 2) for z in Z], round(float((abs(w.W[c][:, kc]).sum(1).A1 if hasattr(abs(w.W[c][:, kc]).sum(1), "A1") else np.asarray(abs(w.W[c][:, kc]).sum(1)).ravel()).mean() / tot[c].mean()), 2), str(t.synonyms.iloc[c[0]])[:40])
