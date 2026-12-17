"""Plan part C reading: which cell types carry smell, wind side, and their combination; where it stops."""
import scipy.sparse as sp, pandas as pd, json
from common import *
from c_trace import COND
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.rate_loop import Ports
w = load_wiring("left_orns+even"); p = Ports(w, 15.0); typ = p.typ; side = w.side; tw = w.twin
A = abs(w.W).tocsr(); tot = np.asarray(A.sum(1)).ravel(); A = sp.diags(1 / np.maximum(tot, 1)) @ A
tcode, tn = pd.factorize(typ); n = len(tn); one = lambda m: sp.csr_matrix((np.ones(m.sum()), (np.flatnonzero(m), tcode[m])), shape=(len(typ), n))
cnt = np.bincount(tcode, minlength=n); T = (sp.diags(1 / cnt) @ one(np.ones(len(typ), bool)).T @ A @ one(np.ones(len(typ), bool))).toarray()   # post type x pre type share
T[:, tn == ""] = 0; T[tn == "", :] = 0
def layer(src):
    L = np.full(n, 99); L[src] = 0
    for k in range(1, 9):
        new = (L == 99) & (T[:, L < k].max(1) >= .01); L[new] = k
    return L
Ls = layer(np.char.startswith(tn.astype(str), "ORN_")); Lw = layer(np.isin(tn, typ[np.concatenate(list(p.jo.values()))]))
back = np.full(n, 99); back[tn == "DNa02"] = 0
for k in range(1, 9):
    new = (back == 99) & (T[back < k].max(0) >= .01); back[new] = k
Li, Ri = side == "left", side == "right"
def tm(r, m): return np.bincount(tcode[m], r[m], n) / np.maximum(np.bincount(tcode[m], minlength=n), 1)
ix = {c: i for i, c in enumerate(COND)}; S = .135
def effects(R):
    r = {c: (tm(R[:, i], Li), tm(R[:, i], Ri)) for c, i in ix.items()}
    d = lambda a, s: r[a, s][0] - r[a, s][1]
    e = {"rest": (r[None, 0.][0] + r[None, 0.][1]) / 2, "smell": sum(r[None, S]) / 2 - sum(r[None, 0.]) / 2}
    for a in (45, 90, 135, 166):
        e[f"side{a}"] = (d(a, 0.) - d(-a, 0.)) / 2; e[f"both{a}"] = (d(a, S) - d(-a, S)) / 2 - e[f"side{a}"]
    e["wind_even"] = sum(sum(r[a, 0.]) / 2 for a in (90, -90)) / 2 - e["rest"]
    e["smell_wind_even"] = sum(sum(r[a, S]) / 2 - sum(r[a, 0.]) / 2 for a in (90, -90)) / 2 - e["smell"]
    return e
res = {b: [effects(np.load(OUT / f"c_{b}{d}.npy")) for d in SEEDS] for b in "RT"}
E = {b: {k: np.stack([x[k] for x in res[b]]) for k in res[b][0]} for b in "RT"}
def carry(X): m, s = X.mean(0), X.std(0, ddof=1); return (abs(m) >= 1) & (abs(m) > s) & (abs(np.sign(X).sum(0)) == 4) & (tn != "")
if __name__ == "__main__":
    np.set_printoptions(precision=2, suppress=True, linewidth=200)
    for b in "RT":
        print("=====", {"R": "recordings only", "T": "taught"}[b])
        for k, L in (("smell", Ls), ("side90", Lw), ("side166", Lw), ("both90", np.minimum(Ls, Lw)), ("both166", np.minimum(Ls, Lw))):
            c = carry(E[b][k]); print(k, "types carrying", c.sum(), "by layer:", {int(l): f"{(c & (L == l)).sum()}/{(L == l).sum()}" for l in range(0, 6)}, "| by steps to DNa02:", {int(l): f"{(c & (back == l)).sum()}/{(back == l).sum()}" for l in range(0, 5)})
    show = ["DNa02", "DNa01", "DNa03", "DNg97", "DNg100", "LAL138", "ER1_a", "ER1_b", "ER3a_a", "PFNa", "PFNd", "PFNv", "FB5AB", "hDeltaC", "hDeltaK", "FC2A", "FC2B", "FC2C", "PFL3", "PFL2", "CL249", "SAD008", "DNge123", "DM1_lPN", "VA2_adPN", "DM4_adPN", "DM2_lPN", "AN03A008", "LAL121", "CB0683"]
    for b in "RT":
        print(b); print(pd.DataFrame({k: [f"{E[b][k][:, tn == t].mean():.1f}±{E[b][k][:, tn == t].std(ddof=1):.1f}" if (tn == t).any() else "-" for t in show] for k in ("rest", "smell", "side45", "side90", "side135", "side166", "both45", "both90", "both135", "both166")}, index=show).to_string())
    D = {b: E[b]["side90"] * 0 for b in "RT"}
