"""After the memory step: every cell type outside the memory centre whose direct input from it changed (rest, odors, vinegar on one or both antennae) gets its own input gain and resting drive re-fitted
so that its cells fire as they did before the step. Two numbers per type, gain within +-40%, receptors and memory centre untouched, one step, applied only to types whose DIRECT input from the memory centre changed (repeated rounds over all types ran away: first try, not used). No new target: 'before' is the repaired brain that came in.
usage (card.sh): restore.py REFERENCE.pt IN.pt OUT.pt"""
import sys; REF, FIN, FOUT = sys.argv[1:4]; sys.argv = sys.argv[:1]
import json, scipy.sparse as sp
from common import *
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").to_numpy(str); kl = w.table["class"].fillna("").to_numpy(str); ti = w.type_index; nt = len(w.types); m, p = build(4)
S = (kl == "Kenyon_Cell") | (ty == "APL") | (ty == "DPM") | np.char.startswith(ty, "MBON"); fixed = S.copy(); fixed[p.inputs] = True; fixed |= np.isin(kl, ["ALPN", "ALLN"])   # the smell relay stays frozen, as in fit5
ODOR = json.load(open("runs/rate-fit/odor_glom_hz.json")); g_ = np.array(p.glom); base = p.frame(); X = [base]; no = len(p.orn)
for o, d in ODOR.items(): x = base.copy(); x[:no] += np.array([d.get(k, 0.) for k in g_]) * (p.rest > 0); X.append(x)
for c in ((.04, .04), (.135, .135), (.135, 0.), (0., .135)): X.append(p.frame(c))
X = np.stack(X, 1); tot = np.asarray(abs(w.W).sum(1)).ravel(); Wn = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W.tocsr()
def run(sd): m.load_state_dict(sd); net = Batch(m, p, X.shape[1]); net.step(X, 240); return net.step(X, 40)
F = run(torch.load(REF, map_location="cpu", weights_only=True)); sd = torch.load(FIN, map_location="cpu", weights_only=True); g0 = sd["log_gain"].clone(); tys = np.bincount(ti, fixed, nt) > 0; n = np.bincount(ti, minlength=nt); best = None
typ = lambda D: np.bincount(ti, np.abs(D).mean(1), nt) / np.maximum(n, 1)
def report(R, name): e = typ(R - F); print(name, "outside cells' mean |change|", round(float(np.abs(R - F)[~S].mean()), 4), "types off by > 2 Hz", int(((e > 2) & ~tys).sum()), "worst", [(str(w.types[t]), round(float(e[t]), 1)) for t in np.argsort(-e * ~tys)[:5]], flush=True); return float(np.abs(R - F)[~S].mean())
R = run(sd); s0 = report(R, "before"); o = np.exp(sd["log_out"].double().numpy())[ti].astype(np.float32); oF = np.exp(torch.load(REF, map_location="cpu", weights_only=True)["log_out"].double().numpy())[ti].astype(np.float32); sc = float(sd["log_scale"].exp()); g = np.exp(g0.double().numpy())[ti]
# the input each cell gets when everything outside the centre fires as before and the centre as now: one step, no chasing of knock-on changes
MIX = np.where(S[:, None], R, F); dI = np.asarray(Wn[:, S] @ (R[S] * o[S, None] - F[S] * oF[S, None])) * sc * g[:, None]; T = np.flatnonzero((np.bincount(ti, np.abs(dI).mean(1), nt) / np.maximum(n, 1) > .3) & ~tys); print("types whose direct input from the memory centre changed:", len(T))
pos = -np.ones(nt, int); pos[T] = np.arange(len(T)); c = np.flatnonzero(pos[ti] >= 0); tl = torch.as_tensor(pos[ti[c]], device=DEVICE)
I = torch.as_tensor((Wn[c] @ (MIX * o[:, None])).astype(np.float32) * sc, device=DEVICE); Y = torch.as_tensor(F[c], device=DEVICE); G = g0[T].float().to(DEVICE); B = sd["bias"][T].float().to(DEVICE)
dg, db = [torch.zeros(len(T), device=DEVICE, requires_grad=True) for _ in range(2)]; opt = torch.optim.Adam([{"params": [dg], "lr": .01}, {"params": [db], "lr": .2}]); nn = torch.bincount(tl, minlength=len(T))
for it in range(1500):
    d = dg.clamp(-.34, .34); v = (G + d).exp()[tl, None] * I + (B + db)[tl, None]; r = v.clamp(0, 200); r = r + .1 * (v - v.detach()); l = torch.zeros(len(T), device=DEVICE).index_add(0, tl, ((r - Y) ** 2).mean(1)) / nn; L = l.sum() + .003 * (db ** 2).sum() + .3 * (dg ** 2).sum(); opt.zero_grad(); L.backward(); opt.step()
    if it in (0, 1499): print("misfit of those types, Hz rms", round(float(l.mean().sqrt()), 3))
with torch.no_grad(): sd["log_gain"][T] = (G + dg.clamp(-.34, .34)).cpu().to(sd["log_gain"].dtype); sd["bias"][T] = (B + db).cpu().to(sd["bias"].dtype)
s1 = report(run(sd), "after "); torch.save(sd, FOUT); print("saved", FOUT)
