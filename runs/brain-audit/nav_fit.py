"""docs/tracks/nav-fit-PLAN.md: fit the navigation centre (class CX) to its recordings, outside cells clamped. Processor only. usage: nav_fit.py SEED [STEPS]"""
import sys, math, json, time
from common import *
from h_compass import ring, pos, ph, epg, ty, w
from focus import leg_replay
SEED = int(sys.argv[1]); STEPS = int(sys.argv[2]) if len(sys.argv) > 2 else 800
FILE = f"runs/brain-audit/fit5/seed{SEED}.pt"; torch.manual_seed(SEED)
kl = w.table["class"].fillna("").to_numpy(str); sd = w.side; cx = np.flatnonzero((kl == "CX") & (ty != "EPG")); HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]
COND = [(None, 0.), (45, 0.), (135, 0.), (45, .135)]; FULL = [(h, a, s) for a, s in COND for h in HEAD]
bump = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a, s in FULL], 1).astype(np.float32)
m, p = build(4); sdict = torch.load(FILE, map_location="cpu", weights_only=True); m.load_state_dict(sdict); legs = leg_replay(p, "active-24209-left")
# outside rates: the repaired whole brain in the same conditions, heading peak in, mean over the stride
cache = OUT / f"nav_outside{SEED}.npy"
if cache.exists(): R0 = np.load(cache)
else:
    net = Batch(m, p, len(FULL), (epg, bump)); net.step(np.tile(p.frame()[:, None], (1, len(FULL))), 80); R0 = 0
    for j in range(40):
        leg = dict(zip(p.mech_pos, legs[j + 50])); r = net.step(np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=leg) for h, a, s in FULL], 1))
        if j >= 20: R0 = R0 + r / 20
    np.save(cache, R0.astype(np.float32))
g0, b0, o0, scale = [sdict[k].double() for k in ("log_gain", "bias", "log_out", "log_scale")]; ti = torch.as_tensor(w.type_index); tot = np.asarray(abs(w.W).sum(1)).ravel()
import scipy.sparse as sp
Wn = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W.tocsr(); out_all = np.exp(o0[ti].numpy()).astype(np.float32)
ext = np.ones(len(ty), bool); ext[cx] = False; E = torch.as_tensor((Wn[cx][:, ext] @ (R0[ext] * out_all[ext, None])).astype(np.float32)) * float(scale.exp())
Wr = torch.as_tensor(Wn[cx][:, cx].toarray().astype(np.float32)) * float(scale.exp())
u, tl = np.unique(w.type_index[cx], return_inverse=True); tl = torch.as_tensor(tl); G0, B0, O0 = [x[u].float() for x in (g0, b0, o0)]
dg, db, do = [torch.nn.Parameter(torch.zeros(len(u))) for _ in range(3)]; tc, sc = ty[cx], sd[cx]
V0 = torch.as_tensor(R0[cx].astype(np.float32))
def forward(steps=100, last=20, v=None):
    g, b, o = (G0 + dg).exp()[tl, None], (B0 + db)[tl, None], (O0 + do).exp()[tl, None]; v = V0.clone() if v is None else v; acc = 0; drv = b + g * E
    for k in range(steps):
        v = v + .25 * (-v + drv + g * (Wr @ (v.clamp(0, 200) * o))) if not torch.is_grad_enabled() else v + .25 * (-v + drv + g * (Wr @ ((v.clamp(0, 200) + .1 * (v - v.detach())) * o)))
        if k >= steps - last: acc = acc + (v.clamp(0, 200) + (.1 * (v - v.detach()) if torch.is_grad_enabled() else 0)) / last
    return acc, v
idx = lambda pre, s=None, exact=True: torch.as_tensor(np.flatnonzero(((tc == pre) if exact else np.char.startswith(tc, pre)) & (True if s is None else (sc == s))))
# targets
import scipy.io as sio
Z = sio.loadmat(HERE / "lit/nav_data/ConjDataBridge.mat"); L, Rr = Z["conjspikesLbridge"][:, :18], Z["conjspikesRbridge"][::-1, :18]; own = (L + Rr) / 2   # rows -180..180 by 30, + = own side
def at(a): x = (a + 180) / 30; i = int(x); return own[i] * (1 - (x - i)) + own[min(i + 1, 12)] * (x - i)
def samp(curve):  # sorted values a cell shows at 8 headings 45 deg apart, averaged over where its peak falls
    n = len(curve); f = lambda x: np.interp(x % n, np.arange(n + 1), np.r_[curve, curve[0]]); return torch.tensor(np.mean([np.sort(f((np.arange(8) + o) * n / 8)) for o in np.linspace(0, 1, 9)[:-1]], 0), dtype=torch.float32)
PFL3 = np.array([2.2, 2.4, 1.5, 1.7, 2.6, 3.8, 6.5, 10.8, 17.3, 27.3, 36.3, 45.8, 50.6, 45.6, 38.3, 27.3, 15.9, 11.3, 9.1, 6.2, 4.4, 3.1, 2.5, 2.2])
PFL2 = 8 + 4 * np.cos(np.arange(24) * np.pi / 12); C = {c: slice(8 * i, 8 * i + 8) for i, c in enumerate(("none", "w45", "w135", "s45"))}
I = {"PFL3": idx("PFL3"), "PFL2": idx("PFL2"), "hDK": idx("hDeltaK"), "hDC": idx("hDeltaC"), "PFG": idx("PFG", exact=False)}
for s in "LR": I["PFNa" + s] = torch.as_tensor(np.flatnonzero((tc == "PFNa") & (sd[cx] == {"L": "left", "R": "right"}[s]))); I["mp" + s] = torch.as_tensor(np.flatnonzero((np.char.startswith(tc, "PFNm") | np.char.startswith(tc, "PFNp")) & (sd[cx] == {"L": "left", "R": "right"}[s])))
ER = [torch.as_tensor(np.flatnonzero(((tc == t) | np.char.startswith(tc, t + "_")) & (sd[cx] == s))) for t in ("ER1", "ER3a") for s in ("left", "right")]; print({k: len(v) for k, v in I.items()}, "cells", len(cx), "types", len(u), flush=True); assert all(len(v) for v in list(I.values()) + ER)
tPFL3, tPFL2 = samp(PFL3), samp(PFL2); tNa = {(s, c): samp(at(a * (1 if s == "L" else -1))) for s in "LR" for c, a in (("w45", 45), ("w135", 135))}
amp = lambda R, i, c: (lambda x: (x.max(1)[0] - x.min(1)[0]).mean())(R[i][:, C[c]]); srt = lambda R, i, c: R[i][:, C[c]].sort(1)[0]
band = lambda x, lo, hi, s: ((torch.relu(lo - x) + torch.relu(x - hi)) / s) ** 2
def loss(R):
    d = {}; d["PFL3"] = 3 * (((srt(R, I["PFL3"], "none") - tPFL3) / 15) ** 2).mean(); d["PFL2"] = (((srt(R, I["PFL2"], "none") - tPFL2) / 5) ** 2).mean()
    d["PFNa"] = sum((((srt(R, I["PFNa" + s], c) - t) / 10) ** 2).mean() for (s, c), t in tNa.items()) / 2
    q = lambda s, c: R[I["mp" + s]][:, C[c]].mean(); d["PFNmp"] = ((q("L", "w45") - q("L", "none") - 15) / 8) ** 2 + (torch.relu(q("R", "w45") - q("R", "none")) / 8) ** 2
    lr = lambda i, a, b: torch.log((amp(R, i, a) + 1) / (amp(R, i, b) + 1))
    d["hDelta"] = 4 * ((lr(I["hDK"], "s45", "w45") - math.log(1.40)) ** 2 + (lr(I["hDK"], "w45", "none") - math.log(1.18)) ** 2 + (lr(I["PFG"], "s45", "w45") - math.log(1.38)) ** 2 + (lr(I["PFG"], "w45", "none") - math.log(1.31)) ** 2 + (lr(torch.cat([I["hDC"], I["hDK"]]), "s45", "w45") - math.log(1.44)) ** 2)
    d["hD_size"] = sum(band(amp(R, I[k], "w45"), 10, 40, 10) for k in ("hDK", "hDC", "PFG"))
    d["ER"] = sum((((R[i].mean(0) - V0[i].mean(0)) / 4) ** 2).mean() for i in ER)
    tm = torch.zeros(len(u), R.shape[1]).index_add(0, tl, R) / torch.bincount(tl)[:, None]; d["high"] = (torch.relu(tm - 60) / 20).pow(2).mean() * 5 + (torch.relu(R - 120) / 40).pow(2).mean() * 5
    d["reg"] = 1e-3 * ((dg ** 2).sum() + (do ** 2).sum() + ((db / 10) ** 2).sum()); return sum(d.values()), d
if __name__ == "__main__":
    P_ = [dg, db, do]; opt = torch.optim.Adam([{"params": [dg, do], "lr": .03, "lr0": .03}, {"params": [db], "lr": .15, "lr0": .15}]); best = (1e3, [q.detach().clone() for q in P_]); t0 = time.time()
    with torch.no_grad(): dg.add_(.05 * torch.randn_like(dg)); R, _ = forward(); print("outside check: this sub-model against the whole brain, median |diff|", float((R - V0).abs().median()), "max", float((R - V0).abs().max()), {k: round(float(v), 3) for k, v in loss(R)[1].items()}, flush=True)
    state, ok, bad = V0.clone(), 0, 0   # the circuit keeps running between updates, so a slow runaway shows up in the loss (first try: rates drifted to 200 Hz after the fitted window)
    for it in range(STEPS):
        with torch.no_grad(): _, state = forward(100 if it % 10 == 0 else 40, 20, V0.clone() if it % 10 == 0 else state)
        opt.zero_grad(); R, v = forward(60, 20, state); l, d = loss(R); d["drift"] = (((v - state) / 5) ** 2).clamp(max=100).mean() * 3; l = l + d["drift"]; l.backward(); tv = float(l.detach()); state = v.detach().clamp(-400, 400)
        avg = tv if it == 0 else .8 * avg + .2 * tv
        if not math.isfinite(tv) or (best[1] is not None and tv > 4 * best[0] + 2):
            with torch.no_grad(): [q.copy_(s) for q, s in zip(P_, best[1])]
            bad += 1; [gr.__setitem__("lr", max(gr["lr"] * .7, gr["lr0"] / 8)) for gr in opt.param_groups]; opt.state.clear(); state = V0.clone(); avg = best[0]; continue
        if tv < best[0] and it % 10 == 9: best = (tv, [q.detach().clone() for q in P_])   # only after 10 updates of running on (~3 s of fly time)
        torch.nn.utils.clip_grad_norm_(P_, 5.); opt.step(); [gr.__setitem__("lr", min(gr["lr"] * 1.005, gr["lr0"])) for gr in opt.param_groups]
        if it % 25 == 0: print(it, round(tv, 3), "best", round(best[0], 3), "resets", bad, {k: round(float(x), 3) for k, x in d.items()}, round(time.time() - t0), "s", flush=True)
        if it % 50 == 49: torch.save(dict(best=best, it=it), OUT / f"nav{SEED}.ckpt")
    with torch.no_grad():
        [q.copy_(s) for q, s in zip(P_, best[1])]; R, v = forward(); R2, _ = forward(600, 20, v); print("best", best[0], {k: round(float(x), 3) for k, x in loss(R)[1].items()}, "drift over 3 s more: max %.1f Hz, cells > 5 Hz: %d" % (float((R2 - R).abs().max()), int(((R2 - R).abs().max(1)[0] > 5).sum())))
        print("PFL3 sorted", srt(R, I["PFL3"], "none").mean(0).round().tolist(), "target", tPFL3.round().tolist()); print({k: [round(float(amp(R, I[k], c)), 1) for c in C] for k in ("hDK", "hDC", "PFG", "PFL3", "PFNaL", "PFNaR")})
        new = {k: v.clone() for k, v in sdict.items()}; U = torch.as_tensor(u); new["log_gain"][U] += dg.to(new["log_gain"].dtype); new["bias"][U] += db.to(new["bias"].dtype); new["log_out"][U] += do.to(new["log_out"].dtype); torch.save(new, OUT / f"N{SEED}.pt"); print("saved", flush=True)
