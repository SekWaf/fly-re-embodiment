"""confirm-cause-PLAN.md, recipe: make the memory cells fire as hard as recorded (Turner 2008: 4.9 +- 3.0 spikes per odor response; ours about 160).
Memory centre alone (Kenyon cells, APL, DPM, output cells), everything outside clamped to its rates in the same condition in the repaired brain. Per-type numbers only, wiring fixed.
Targets: the ones already used (Kenyon rest, share answering, three output cells) + the firing strength. Everything the centre sends out is held where it was, so the rest of the brain is left alone.
No turn, walk, or smell + wind condition is used. usage (card.sh): mem_fit.py IN.pt OUT.pt [STEPS]"""
import sys; FIN, FOUT = sys.argv[1:3]; STEPS = int(sys.argv[3]) if len(sys.argv) > 3 else 1200; sys.argv = sys.argv[:1]
import json, math, time, scipy.sparse as sp
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
torch.manual_seed(0); w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").to_numpy(str); kl = w.table["class"].fillna("").to_numpy(str); m, p = build(4); sd = torch.load(FIN, map_location="cpu", weights_only=True); m.load_state_dict(sd)
of = lambda t: (ty == t) | np.char.startswith(ty, t + "_"); kcq = kl == "Kenyon_Cell"; S = np.flatnonzero(kcq | (ty == "APL") | (ty == "DPM") | np.char.startswith(ty, "MBON")); ext = np.ones(len(ty), bool); ext[S] = False
ODOR = json.load(open("runs/rate-fit/odor_glom_hz.json")); VRO = ["4-methylcyclohexanol", "3-octanol", "isopentyl acetate", "ethyl acetate"]; g_ = np.array(p.glom); base = p.frame(); X = [base]; no = len(p.orn)
for o, d in ODOR.items(): x = base.copy(); x[:no] += np.array([d.get(k, 0.) for k in g_]) * (p.rest > 0); X.append(x)
for c in (.04, .135): X.append(p.frame((c, c)))
X = np.stack(X, 1); col = {o: i + 1 for i, o in enumerate(ODOR)}; oc = list(col.values()); net = Batch(m, p, X.shape[1]); net.step(X, 160); R0 = net.step(X, 40)
D = DEVICE; t_ = lambda a: torch.as_tensor(np.asarray(a, np.float32), device=D); tot = np.asarray(abs(w.W).sum(1)).ravel(); Wn = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W.tocsr(); ti = w.type_index; sc = float(sd["log_scale"].exp())
oall = np.exp(sd["log_out"].double().numpy())[ti].astype(np.float32); E = t_(Wn[S][:, ext] @ (R0[ext] * oall[ext, None])) * sc; W = t_(Wn[S][:, S].toarray()) * sc
share = np.asarray(abs(Wn[:, S]).sum(1)).ravel(); far = np.flatnonzero(ext & (share > .02)); Wf = t_(Wn[far][:, S].toarray() * np.exp(sd["log_gain"].double().numpy())[ti[far], None] * sc); D0 = Wf @ t_(R0[S] * oall[S, None]); print("cells", len(S), "outside cells kept on their old drive", len(far))
u, tl = np.unique(ti[S], return_inverse=True); tl = torch.as_tensor(tl, device=D); G0, B0, O0 = [sd[k].float()[torch.as_tensor(u)].to(D) for k in ("log_gain", "bias", "log_out")]
kt = torch.as_tensor(np.array([(kcq[S][tl.cpu().numpy() == i]).all() for i in range(len(u))]), device=D); s = 1 / 25.
# first guess: Kenyon cells excite each other strongly (75% of their input); at recorded rates nothing but the 200 Hz ceiling would stop that, so start with that loop at half strength
print("Kenyon gain, output, bias before", [(round(float(a), 2), round(float(b), 2), round(float(c), 1)) for a, b, c in zip(G0[kt].exp(), O0[kt].exp(), B0[kt])])
kk = kcq[S]; Wkk = W[torch.as_tensor(kk, device=D)][:, torch.as_tensor(kk, device=D)].clamp(min=0); x = torch.ones(Wkk.shape[0], 1, device=D)
for _ in range(50): x = Wkk @ x; lam = float(x.norm()); x = x / lam
print("Kenyon loop strength at gain x output = 1:", round(lam, 3)); G0 = torch.where(kt, torch.zeros_like(G0) + math.log(.5), G0); O0 = torch.where(kt, torch.zeros_like(O0) + math.log(min(.5 / lam / .5, 20.)), O0); B0 = torch.where(kt, torch.zeros_like(B0) - 2., B0)
dg, db, do = [torch.nn.Parameter(torch.zeros(len(u), device=D)) for _ in range(3)]; kc = torch.as_tensor(np.flatnonzero(kcq[S]), device=D); V0 = t_(R0[S]); V0[kc] *= s
def forward(steps, last, v):
    g, b, o = (G0 + dg).exp()[tl, None], (B0 + db)[tl, None], (O0 + do).exp()[tl, None]; acc = 0; drv = b + g * E
    for k in range(steps):
        r = v.clamp(0, 200); r = r + .1 * (v - v.detach()); v = v + .25 * (-v + drv + g * (W @ (r * o)))
        if k >= steps - last: r = v.clamp(0, 200); acc = acc + (r + .1 * (v - v.detach())) / last
    return acc, v, o
MBT = {"MBON18": (1.8, 2.7, 35.1, 19.1), "MBON11": (5.8, 4.9, 63.0, 37.3), "MBON06": (7.9, 7.7, 39.0, 27.5)}; MI = {k: torch.as_tensor(np.flatnonzero(of(k)[S]), device=D) for k in MBT}; vc = [col[o] for o in VRO]
oth = torch.as_tensor(np.flatnonzero(np.char.startswith(ty[S], "MBON") & ~(of("MBON18") | of("MBON11") | of("MBON06"))[S]), device=D); R0t = t_(R0[S])
def loss(R, o):
    L = {}; K = R[kc]; d = K[:, oc] - K[:, :1]; q = torch.sigmoid((d - 1) / .3); fr = q.mean(0); st = (q * d).sum(0) / (q.sum(0) + 1e-3)
    L["rest"] = (torch.relu(K[:, 0].mean() - .5) / .4) ** 2; L["share"] = ((torch.relu(.01 - fr) + torch.relu(fr - .11)) / .05).pow(2).mean(); L["strength"] = 3 * torch.log(st.clamp(min=.1) / 4.9).pow(2).mean(); L["top"] = (torch.relu(K - 30) / 10).pow(2).sum(0).mean() / 100
    L["mbon"] = sum(((R[i, 0].mean() - MBT[k][0]) / max(MBT[k][1], 1)) ** 2 + ((R[i][:, vc].mean() - MBT[k][2]) / MBT[k][3]) ** 2 for k, i in MI.items()) / 6
    L["others"] = .3 * ((R[oth] - R0t[oth]) / 10).pow(2).mean(); L["sent out"] = .02 * ((Wf @ (R * o) - D0) / 3).pow(2).clamp(max=100).mean(); L["reg"] = 1e-3 * (dg.pow(2).sum() + do.pow(2).sum() + (db / 5).pow(2).sum()); return L
P_ = [dg, db, do]; opt = torch.optim.Adam([{"params": [dg, do], "lr": .012, "lr0": .012}, {"params": [db], "lr": .03, "lr0": .03}]); best = (1e9, [q.detach().clone() for q in P_]); st = V0.clone(); t0 = time.time(); bad = 0
for it in range(STEPS):
    t1 = time.perf_counter()
    with torch.no_grad():
        if it % 10 == 0: st = V0.clone()
        st = forward(100 if it % 10 == 0 else 40, 20, st)[1]
    opt.zero_grad(); R, v, o = forward(60, 20, st); L = loss(R, o); L["drift"] = ((v.clamp(0, 200) - st.clamp(0, 200)) / 2).pow(2).sum(0).mean() / 50; l = sum(L.values()); l.backward(); tv = float(l.detach()); st = v.detach().clamp(-400, 400)
    if not math.isfinite(tv) or (tv > 5 * best[0] + 5 and it > 30):
        with torch.no_grad(): [q.copy_(b) for q, b in zip(P_, best[1])]
        bad += 1; [gr.__setitem__("lr", max(gr["lr"] * .7, gr["lr0"] / 10)) for gr in opt.param_groups]; opt.state.clear(); st = V0.clone(); continue
    if tv < best[0] and it % 10 == 9: best = (tv, [q.detach().clone() for q in P_])
    torch.nn.utils.clip_grad_norm_(P_, 5.); opt.step(); torch.cuda.synchronize() if D == "cuda" else None; time.sleep(1.3 * (time.perf_counter() - t1))   # card at most ~45% busy
    if it % 50 == 0: print(it, round(tv, 3), "best", round(best[0], 3), "resets", bad, {k: round(float(x), 3) for k, x in L.items()}, round(time.time() - t0), "s", flush=True)
with torch.no_grad():
    [q.copy_(b) for q, b in zip(P_, best[1])]; R, v, o = forward(200, 20, V0.clone()); R2 = forward(600, 20, v)[0]; K = (R[kc][:, oc] - R[kc][:, :1]); print("best", round(best[0], 3), {k: round(float(x), 3) for k, x in loss(R, o).items()}, "drift 1 to 4 s max", round(float((R2 - R).abs().max()), 2))
    print("share", (K > 1).float().mean(0).cpu().numpy().round(3), "strength", [round(float(K[:, i][K[:, i] > 1].mean()), 1) for i in range(len(oc))]); new = {k: v.clone() for k, v in sd.items()}; U = torch.as_tensor(u)
    for k, a in (("log_gain", G0 + dg), ("bias", B0 + db), ("log_out", O0 + do)): new[k][U] = a.detach().cpu().to(new[k].dtype)
    torch.save(new, FOUT); print("saved", FOUT)
