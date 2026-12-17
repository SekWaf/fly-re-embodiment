"""Can the first smell relay be made to fire as recorded at all? Antennal lobe alone (receptors clamped; relay + local cells), same wiring, per-type numbers only.
Targets = the ones fit4.py already used: Olsen 2010 (13 points), Gaudry 2013 side ratios, resting ranges. Nothing new is fitted. usage: relay_fit.py SEED [STEPS]"""
import sys, json, time, scipy.sparse as sp
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.rate_loop import Ports
SEED = int(sys.argv[1]); STEPS = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
torch.set_num_threads(2); torch.manual_seed(SEED)
w = load_wiring("left_orns+even"); p = Ports(w, 15.0); typ = p.typ; kl = w.table["class"].fillna("").astype(str).to_numpy(); side = w.side
tot = np.asarray(abs(w.W).sum(1)).ravel(); W = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W
cell = np.flatnonzero((kl == "ALPN") | (kl == "ALLN")); orn = p.orn; glom = np.array(p.glom); spont = p.rest
Wo = torch.from_numpy(W[cell][:, orn].toarray().astype(np.float32)); Wr = torch.from_numpy(W[cell][:, cell].toarray().astype(np.float32))
keys = [f"c{min(i, w.twin[i])}" if typ[i] == "" else typ[i] for i in cell]; u, ti = np.unique(keys, return_inverse=True); ti = torch.from_numpy(ti)
gt, oi = np.unique(glom, return_inverse=True); oi = torch.from_numpy(oi)
print("cells", len(cell), "types", len(u), "share of their input that comes from receptors or these cells:", round(float((abs(W[cell][:, orn]).sum() + abs(W[cell][:, cell]).sum()) / len(cell)), 2))
OLS = {"DM1": (144, 44.8), "DM4": (170, 16.3), "DL5": (167, 11.8), "VM7d": (163, 12.4)}; ant = p.antennal; sg = side[orn]
C, T = [spont], []
add = lambda f: spont + f * (spont > 0)
for g, (r, s) in OLS.items():
    for x in (10, 30, 100): T.append(("o", len(C), g, r * x**1.5 / (x**1.5 + s**1.5))); C.append(add(x * (glom == g)))
s_ = 10.63 / 190 * (30 + 20 * (len(gt) - 1)); T.append(("o", len(C), "DM4", 170 * 30**1.5 / (30**1.5 + 16.3**1.5 + s_**1.5))); C.append(add(20. + 10 * (glom == "DM4")))
for g, q in (("DM1", 1.86), ("DM6", 1.47)):
    for x in (30, 100): T.append(("g", len(C), g, q)); C.append(add(x * (glom == g) * (sg == "left")))
v = len(C); C.append(spont + p.pattern * .135)   # vinegar: watched, never fitted
X = torch.from_numpy(np.stack(C, 1).astype(np.float32))
pn = {(g, s): torch.from_numpy(np.flatnonzero((kl[cell] == "ALPN") & np.char.startswith(typ[cell], g + "_") & (side[cell] == s))) for g in gt for s in ("left", "right")}
ln = torch.from_numpy(np.flatnonzero(kl[cell] == "ALLN")); allpn = [i for i in pn.values() if len(i)]
lg = torch.nn.Parameter(.05 * torch.randn(len(u)) + .5); lo = torch.nn.Parameter(torch.zeros(len(u))); oo = torch.nn.Parameter(torch.zeros(len(gt))); b = torch.nn.Parameter(torch.zeros(len(u)))
Z = torch.load(OUT / f"relay{SEED}.pt", weights_only=False)
with torch.no_grad(): lg.copy_(Z["log_gain"]); lo.copy_(Z["log_out"]); oo.copy_(Z["log_out_orn"]); b.copy_(Z["bias"])
opt = torch.optim.Adam([{"params": [lg, lo, oo], "lr": .01}, {"params": [b], "lr": .05}])
def forward(steps=240, last=20, mid=False):
    g, o, bb = lg.exp()[ti, None], lo.exp()[ti, None], b[ti, None]; drive = bb + g * (Wo @ (X * oo.exp()[oi, None])); vv = torch.zeros(len(cell), X.shape[1]); r = vv; acc = 0; m_ = 0
    for k in range(steps):
        vv = vv + .25 * (-vv + drive + g * (Wr @ (r * o))); r = vv.clamp(0, 200); r = r + .1 * (vv - vv.detach())
        if 60 <= k < 80: m_ = m_ + r / 20
        if k >= steps - last: acc = acc + r / last
    return (acc, m_) if mid else acc
def loss(R):
    L, rep = [], []
    for k, c, g, t in T:
        if k == "o":
            for s in ("left", "right"): y = R[pn[g, s], c].mean() - R[pn[g, s], 0].mean(); L.append(3 * ((y - t) / max(t, 10)) ** 2 / 26)
            rep.append((g, round(t, 1), round(float(y), 1)))
        else: L.append((torch.log((R[pn[g, "left"], c].mean() + 1) / (R[pn[g, "right"], c].mean() + 1)) - np.log(t)) ** 2 / 4)
    z = torch.stack([R[i, 0].mean() for i in allpn]); L.append(((torch.relu(1 - z) ** 2 + torch.relu(z - 10) ** 2) / 25).mean()); z = R[ln, 0].mean(); L.append((torch.relu(2 - z) ** 2 + torch.relu(z - 8) ** 2) / 25)
    L.append(1e-4 * sum((q ** 2).sum() for q in (lg, lo, oo, b / 10))); return sum(L), rep
best = (9e9, None); t0 = time.time()
for it in range(STEPS):
    opt.zero_grad(); R, M = forward(mid=True); l, rep = loss(R); l = l + .02 * ((R - M) / 5).square().sum(0).mean(); l.backward(); tv = float(l)
    if tv < best[0]: best = (tv, [q.detach().clone() for q in (lg, lo, oo, b)])
    elif tv > 3 * best[0]:
        with torch.no_grad():
            for q, s in zip((lg, lo, oo, b), best[1]): q.copy_(s)
        for gr in opt.param_groups: gr["lr"] *= .6
        opt.state.clear(); continue
    torch.nn.utils.clip_grad_norm_([lg, lo, oo, b], 5.); opt.step()
    if it % 100 == 0: print(it, round(tv, 4), round(best[0], 4), round(time.time() - t0), "s", flush=True)
with torch.no_grad():
    for q, s in zip((lg, lo, oo, b), best[1]): q.copy_(s)
    R = forward(); _, rep = loss(R); print("best", best[0]); [print("  ", *x) for x in rep]
    R2 = forward(800, 40); print("drift 1.2 to 4 s:", float((R2 - R).abs().max()), "Hz max")
    for g in ("DM1", "DM2", "DM4", "VA2", "VM7d", "DM5"): print("vinegar (never fitted)", g, round(float(R[pn[g, "left"], v].mean() - R[pn[g, "left"], 0].mean()), 1))
torch.save(dict(types=list(u), glom=list(gt), log_gain=lg.detach(), log_out=lo.detach(), log_out_orn=oo.detach(), bias=b.detach(), loss=best[0]), OUT / f"settled{SEED}.pt")
