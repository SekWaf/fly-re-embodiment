"""Recipe v2 of nav_fit.py (confirm-cause-PLAN.md): PFNa weighs 3x (v1 fell short of its range), PFNd and PFNv get their recorded wind change (4 and 2 Hz, Currier 2020; v1 left them free and they went wrong), the circuit must also
be steady WITHOUT a heading peak (N33 was not), and the steering cells get the recorded table of firing by heading AND goal (Mussells Pires 2024 Fig. 3f) with the goal cells (FC2) held at a 30 Hz goal peak
(size assumed), in place of the heading-only curve. Nothing else changed. usage: nav2.py SEED IN.pt OUT.pt [STEPS]"""
import sys, math, json, time
from common import *
from h_compass import ring, pos, ph, epg, ty, w
from focus import leg_replay
SEED = int(sys.argv[1]); FILE, FOUT = sys.argv[2:4]; STEPS = int(sys.argv[4]) if len(sys.argv) > 4 else 1200
sys.argv = sys.argv[:1]; torch.manual_seed(SEED + 1000 * int(__import__("os").environ.get("NAV_TRY", 0)))
kl = w.table["class"].fillna("").to_numpy(str); sd = w.side; cx = np.flatnonzero((kl == "CX") & (ty != "EPG")); HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]
COND = [(None, 0.), (45, 0.), (135, 0.), (45, .135)]; FULL = [(h, a, s) for a, s in COND for h in HEAD] + [(None, a, s) for a, s in COND]   # last 4 columns: no heading peak
bump = np.stack([np.full(len(ph), .5) if h is None else 50 * np.maximum(0, np.cos(ph - h)) for h, a, s in FULL], 1).astype(np.float32)
m, p = build(4); sdict = torch.load(FILE, map_location="cpu", weights_only=True); m.load_state_dict(sdict); legs = leg_replay(p, "active-24209-left")
# outside rates: the repaired whole brain in the same conditions, heading peak in, mean over the stride
if True:
    net = Batch(m, p, len(FULL), (epg, bump)); net.step(np.tile(p.frame()[:, None], (1, len(FULL))), 80); R0 = 0
    for j in range(40):
        leg = dict(zip(p.mech_pos, legs[j + 50])); r = net.step(np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=leg) for h, a, s in FULL], 1))
        if j >= 20: R0 = R0 + r / 20
if DEVICE == "cuda": torch.set_default_device("cuda")
sdict = {k: v.to(DEVICE) for k, v in sdict.items()}
g0, b0, o0, scale = [sdict[k].double() for k in ("log_gain", "bias", "log_out", "log_scale")]; ti = torch.as_tensor(w.type_index).to(DEVICE); tot = np.asarray(abs(w.W).sum(1)).ravel()
import scipy.sparse as sp
Wn = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W.tocsr(); out_all = np.exp(o0[ti].cpu().numpy()).astype(np.float32)
ext = np.ones(len(ty), bool); ext[cx] = False; E = torch.as_tensor((Wn[cx][:, ext] @ (R0[ext] * out_all[ext, None])).astype(np.float32)) * float(scale.exp())
Wr = torch.as_tensor(Wn[cx][:, cx].toarray().astype(np.float32)) * float(scale.exp())
u, tl = np.unique(w.type_index[cx], return_inverse=True); tl = torch.as_tensor(tl); G0, B0, O0 = [x[u].float() for x in (g0, b0, o0)]
dg, db, do = [torch.nn.Parameter(torch.zeros(len(u))) for _ in range(3)]; tc, sc = ty[cx], sd[cx]
V0 = torch.as_tensor(R0[cx].astype(np.float32))
# goal conditions: heading k (outside as in the 'none' column k) x goal j, goal cells clamped; frame from the wiring: goal-cell column c points to (5.5 - 2c) / 16 of a turn
import re as _re
ins = w.table.instance.fillna("").to_numpy(str)[cx]; U16 = 2 * np.pi / 16
fc = np.flatnonzero(np.char.startswith(tc, "FC2")); fph = np.array([((5.5 - 2 * int(_re.search(r"_C(\d+)", ins[i])[1])) % 16) * U16 for i in fc])
GOAL = [(k, j) for k in range(8) for j in range(8)]; NG = len(GOAL); base_n = E.shape[1]
E = torch.cat([E, E[:, [k for k, j in GOAL]]], 1); V0 = torch.cat([V0, V0[:, [k for k, j in GOAL]]], 1)
MASK = torch.zeros(len(cx), base_n + NG, dtype=torch.bool); FV = torch.zeros(len(cx), base_n + NG)
for n, (k, j) in enumerate(GOAL): MASK[fc, base_n + n] = True; FV[fc, base_n + n] = torch.as_tensor(2 + 30 * np.maximum(0, np.cos(fph - HEAD[j])), dtype=torch.float32)
V0 = torch.where(MASK, FV, V0)
def forward(steps=100, last=20, v=None):
    g, b, o = (G0 + dg).exp()[tl, None], (B0 + db)[tl, None], (O0 + do).exp()[tl, None]; v = V0.clone() if v is None else v; acc = 0; drv = b + g * E
    for k in range(steps):
        v = v + .25 * (-v + drv + g * (Wr @ (v.clamp(0, 200) * o))) if not torch.is_grad_enabled() else v + .25 * (-v + drv + g * (Wr @ ((v.clamp(0, 200) + .1 * (v - v.detach())) * o)))
        v = torch.where(MASK, FV, v)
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
I2 = {t: [torch.as_tensor(np.flatnonzero(((tc == t) | np.char.startswith(tc, t + "_")) & (sd[cx] == s))) for s in ("left", "right")] for t in ("PFNd", "PFNv")}; assert all(len(i) for v in I2.values() for i in v)
ER = [torch.as_tensor(np.flatnonzero(((tc == t) | np.char.startswith(tc, t + "_")) & (sd[cx] == s))) for t in ("ER1", "ER3a") for s in ("left", "right")]; print({k: len(v) for k, v in I.items()}, "cells", len(cx), "types", len(u), flush=True); assert all(len(v) for v in list(I.values()) + ER)
src = open(HERE / "nav_numbers.py").read(); exec(src[:src.index("return out") + len("return out")])
A3 = [[x for x in q if x is not None] for q in Book("mussells_source.xlsx").rows("Fig_3f")[1:]]; A3 = np.array([q for q in A3 if len(q) == 3])   # heading, goal (relative to the cell), spikes/s; 64 bins
TB = np.zeros((8, 8)); bins = np.arange(-157.5, 180, 45)
for hh, gg, v in A3: TB[list(bins).index(hh), list(bins).index(gg)] = v
def tab(h, g):   # periodic bilinear look-up, degrees
    x, y = ((h + 157.5) / 45) % 8, ((g + 157.5) / 45) % 8; i, j = int(x), int(y); a, b = x - i, y - j; i1, j1 = (i + 1) % 8, (j + 1) % 8
    return TB[i, j] * (1 - a) * (1 - b) + TB[i1, j] * a * (1 - b) + TB[i, j1] * (1 - a) * b + TB[i1, j1] * a * b
pf = np.flatnonzero((tc == "PFL3") & ~np.char.endswith(ins, "irreg")); hp = np.array([pos[_re.search(r"_([LR]\d)_", ins[i])[1]] * U16 for i in pf]); sg = np.where(sc[pf] == "left", 1., -1.)
TG = torch.as_tensor(np.array([[tab(math.degrees(math.remainder(sg[c] * (HEAD[k] - hp[c]), 2 * math.pi)), math.degrees(math.remainder(sg[c] * (HEAD[j] - hp[c]), 2 * math.pi))) for k, j in GOAL] for c in range(len(pf))]), dtype=torch.float32)
PF = torch.as_tensor(pf); print("steering-cell goal table: cells", len(pf), "range", float(TG.min()), float(TG.max()), "goal-cell columns", sorted(set(np.round(np.degrees(fph)).tolist())))
tPFL3, tPFL2 = samp(PFL3), samp(PFL2); tNa = {(s, c): samp(at(a * (1 if s == "L" else -1))) for s in "LR" for c, a in (("w45", 45), ("w135", 135))}
amp = lambda R, i, c: (lambda x: (x.max(1)[0] - x.min(1)[0]).mean())(R[i][:, C[c]]); srt = lambda R, i, c: R[i][:, C[c]].sort(1)[0]
band = lambda x, lo, hi, s: ((torch.relu(lo - x) + torch.relu(x - hi)) / s) ** 2
import os
if os.environ.get("SCRAMBLE") == "1":   # step 4 control: the same numbers attached to the wrong conditions: smell <-> clean, wind sides exchanged, steering sides exchanged
    C["w45"], C["s45"] = C["s45"], C["w45"]; I["PFNaL"], I["PFNaR"] = I["PFNaR"], I["PFNaL"]; I["mpL"], I["mpR"] = I["mpR"], I["mpL"]; I2 = {t: v[::-1] for t, v in I2.items()}
    TG = torch.as_tensor(np.array([[tab(math.degrees(math.remainder(-sg[c] * (HEAD[k] - hp[c]), 2 * math.pi)), math.degrees(math.remainder(-sg[c] * (HEAD[j] - hp[c]), 2 * math.pi))) for k, j in GOAL] for c in range(len(pf))]), dtype=torch.float32)
    print("SCRAMBLED targets")
def loss(R):
    d = {}; d["goal"] = 3 * (((R[PF, base_n:] - TG) / 15) ** 2).mean(); d["PFL3"] = 3 * (((srt(R, I["PFL3"], "none") - tPFL3) / 15) ** 2).mean();   # v3: heading-only curve kept as well (v2 lost it: swing 24)
    d["PFL2"] = (((srt(R, I["PFL2"], "none") - tPFL2) / 5) ** 2).mean()
    d["PFNa"] = float(os.environ.get("PFNA_W", 3)) * sum((((srt(R, I["PFNa" + s], c) - t) / 10) ** 2).mean() for (s, c), t in tNa.items()) / 2
    t45 = tNa["L", "w45"]; own45 = srt(R, I["PFNaL"], "w45"); d["PFNa_peak"] = float(os.environ.get("PEAK_W", .3)) * ((own45[:, -1].mean() - t45[-1]) / 4) ** 2   # v6: the recorded own-side peak (30.8 Hz at the best of 8 headings) as a target of its own
    q = lambda s, c: R[I["mp" + s]][:, C[c]].mean(); d["PFNmp"] = ((q("L", "w45") - q("L", "none") - 15) / 8) ** 2 + (torch.relu(q("R", "w45") - q("R", "none")) / 8) ** 2
    for t, v, q in (("PFNd", 4., 2.), ("PFNv", 2., 1.)): d[t] = ((torch.stack([(R[i, 33].mean() - R[i, 32].mean()).abs() for i in I2[t]]).max() - v) / q) ** 2
    lr = lambda i, a, b: torch.log((amp(R, i, a) + 1) / (amp(R, i, b) + 1))
    d["hDelta"] = 4 * ((lr(I["hDK"], "s45", "w45") - math.log(1.40)) ** 2 + (lr(I["hDK"], "w45", "none") - math.log(1.18)) ** 2 + (lr(I["PFG"], "s45", "w45") - math.log(1.38)) ** 2 + (lr(I["PFG"], "w45", "none") - math.log(1.31)) ** 2 + (lr(torch.cat([I["hDC"], I["hDK"]]), "s45", "w45") - math.log(1.44)) ** 2)
    d["hD_size"] = sum(band(amp(R, I[k], "w45"), 10, 40, 10) for k in ("hDK", "hDC", "PFG"))
    d["ER"] = sum((((R[i].mean(0) - V0[i].mean(0)) / 4) ** 2).mean() for i in ER)
    tm = torch.zeros(len(u), R.shape[1]).index_add(0, tl, R) / torch.bincount(tl)[:, None]; d["high"] = (torch.relu(tm - 60) / 20).pow(2).mean() * 5 + (torch.relu(R - 120) / 40).pow(2).mean() * 5
    d["reg"] = 1e-3 * ((dg ** 2).sum() + (do ** 2).sum() + ((db / 10) ** 2).sum()); return sum(d.values()), d
if __name__ == "__main__":
    P_ = [dg, db, do]; LR = float(os.environ.get("NAV_LR", .03)); opt = torch.optim.Adam([{"params": [dg, do], "lr": LR, "lr0": LR}, {"params": [db], "lr": 5 * LR, "lr0": 5 * LR}]); best = (1e3, [q.detach().clone() for q in P_]); t0 = time.time(); vbest = (1e9, best[1], -1)
    with torch.no_grad(): dg.add_((.05 if LR > .02 else 0.) * torch.randn_like(dg)); R, _ = forward(); print("outside check: this sub-model against the whole brain, median |diff|", float((R - V0).abs().median()), "max", float((R - V0).abs().max()), {k: round(float(v), 3) for k, v in loss(R)[1].items()}, flush=True)
    state, ok, bad = V0.clone(), 0, 0   # the circuit keeps running between updates, so a slow runaway shows up in the loss (first try: rates drifted to 200 Hz after the fitted window)
    for it in range(STEPS):
        t1 = time.perf_counter()
        with torch.no_grad(): _, state = forward(100 if it % 10 == 0 else 40, 20, V0.clone() if it % 10 == 0 else state)
        opt.zero_grad(); R, v = forward(60, 20, state); l, d = loss(R); d["drift"] = (((v - state) / 5) ** 2).clamp(max=100).mean() * 3; l = l + d["drift"]; l.backward(); tv = float(l.detach()); state = v.detach().clamp(-400, 400)
        avg = tv if it == 0 else .8 * avg + .2 * tv
        if not math.isfinite(tv) or (best[1] is not None and tv > 4 * best[0] + 2):
            with torch.no_grad(): [q.copy_(s) for q, s in zip(P_, best[1])]
            bad += 1; [gr.__setitem__("lr", max(gr["lr"] * .7, gr["lr0"] / 8)) for gr in opt.param_groups]; opt.state.clear(); state = V0.clone(); avg = best[0]; continue
        if it % 50 == 49 or it == STEPS - 1:   # v7: what is saved is the version that is best after 3 s of running on its own, not the best single moment (brain 33, v6)
            with torch.no_grad():
                _, va = forward(500, 20, V0.clone()); Rb, vb = forward(100, 20, va); lv, _ = loss(Rb); lv = float(lv + (((vb.clamp(0, 200) - va.clamp(0, 200)) / 5) ** 2).clamp(max=100).mean() * 3 + (torch.relu((vb.clamp(0, 200) - va.clamp(0, 200)).abs().max(1)[0] - 2) / 5).clamp(max=3).mean() * 3)   # v8: cells still moving count one by one
            if lv < vbest[0]: vbest = (lv, [q.detach().clone() for q in P_], it)
            print("after 3 s:", it, round(lv, 3), "best", round(vbest[0], 3), "at", vbest[2], flush=True)
        if tv < best[0] and it % 10 == 9: best = (tv, [q.detach().clone() for q in P_])   # only after 10 updates of running on (~3 s of fly time)
        torch.nn.utils.clip_grad_norm_(P_, 5.); opt.step(); torch.cuda.synchronize() if DEVICE == "cuda" else None; time.sleep(1.3 * (time.perf_counter() - t1) if DEVICE == "cuda" else 0); [gr.__setitem__("lr", min(gr["lr"] * 1.005, gr["lr0"] * (.1 + .45 * (1 + math.cos(math.pi * it / STEPS))))) for gr in opt.param_groups]   # v6b: steps shrink to a tenth
        if it % 25 == 0: print(it, round(tv, 3), "best", round(best[0], 3), "resets", bad, {k: round(float(x), 3) for k, x in d.items()}, round(time.time() - t0), "s", flush=True)
    with torch.no_grad():
        [q.copy_(s) for q, s in zip(P_, vbest[1])]; R, v = forward(); R2, _ = forward(600, 20, v); print("best", vbest[0], {k: round(float(x), 3) for k, x in loss(R)[1].items()}, "drift over 3 s more: max %.1f Hz, cells > 5 Hz: %d" % (float((R2 - R).abs().max()), int(((R2 - R).abs().max(1)[0] > 5).sum())))
        print("PFL3 sorted", srt(R, I["PFL3"], "none").mean(0).round().tolist(), "target", tPFL3.round().tolist()); print({k: [round(float(amp(R, I[k], c)), 1) for c in C] for k in ("hDK", "hDC", "PFG", "PFL3", "PFNaL", "PFNaR")})
        new = {k: v.clone() for k, v in sdict.items()}; U = torch.as_tensor(u); new["log_gain"][U] += dg.to(new["log_gain"].dtype); new["bias"][U] += db.to(new["bias"].dtype); new["log_out"][U] += do.to(new["log_out"].dtype); torch.save({k: v.cpu() for k, v in new.items()}, FOUT); print("saved", flush=True)
