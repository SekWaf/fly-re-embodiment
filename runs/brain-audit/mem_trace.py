"""Where does the memory-cell step (M) disturb the rest of the brain? Whole brain F vs M, same inputs. Also: M with the centre held at F's firing (strengths changed only), to see what is sent out wrongly."""
from common import *
import scipy.sparse as sp
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").to_numpy(str); kl = w.table["class"].fillna("").to_numpy(str); ti = w.type_index; m, p = build(4)
S = (kl == "Kenyon_Cell") | (ty == "APL") | (ty == "DPM") | np.char.startswith(ty, "MBON"); X = np.stack([p.frame(), p.frame((.135, .135)), p.frame((.135, 0.)), p.frame((0., .135))], 1); cn = ["rest", "both", "left", "right"]
tot = np.asarray(abs(w.W).sum(1)).ravel(); Wn = sp.diags((1 / np.maximum(tot, 1)).astype(np.float32)) @ w.W.tocsr(); n = np.bincount(ti)
def rates(f):
    sd = torch.load(f, map_location="cpu", weights_only=True); m.load_state_dict(sd); b = Batch(m, p, 4); b.step(X, 160); return b.step(X, 40), sd
for d in (31, 32, 34):
    F, sf = rates(f"runs/brain-audit/fit5/seed{d}.pt"); M, sm = rates(f"runs/brain-audit/out/M{d}.pt"); sc = float(sf["log_scale"].exp()); g = np.exp(sf["log_gain"].double().numpy())[ti]
    of_, om = [np.exp(s["log_out"].double().numpy())[ti] for s in (sf, sm)]; dsent = np.asarray(Wn[:, S] @ (M[S] * om[S, None] - F[S] * of_[S, None])) * sc * g[:, None]; D = M - F
    tm = lambda A: np.stack([np.bincount(ti, A[:, c]) / n for c in range(4)], 1); TD, TS = tm(D), tm(dsent); inS = np.bincount(ti, S) > 0
    print(f"== {d} groups: mean |change| Hz", {k: np.abs(D[q]).mean(0).round(2).tolist() for k, q in dict(receptors=kl == "ORN", relay=kl == "ALPN", local=kl == "ALLN", LH=np.char.startswith(ty, "LH"), MBON=np.char.startswith(ty, "MBON"), DAN=kl == "DAN", CX=kl == "CX", LAL=np.char.startswith(ty, "LAL"), DN=np.char.startswith(ty, "DN"), all=~S).items()})
    o = [t for t in np.argsort(-np.abs(TS).max(1)) if not inS[t]][:14]; print("  input sent out changed most (mV-like, change of firing, share of input from the centre):", [(str(w.types[t]), int(n[t]), TS[t].round(1).tolist(), TD[t].round(1).tolist(), round(float(np.asarray(abs(Wn[ti == t][:, S]).sum(1)).mean()), 3)) for t in o])
    o = [t for t in np.argsort(-np.abs(TD).max(1)) if inS[t]][:8]; print("  centre cells changed most:", [(str(w.types[t]), F[ti == t].mean(0).round(1).tolist(), M[ti == t].mean(0).round(1).tolist(), (round(float(sf["log_out"][t].exp()), 2), round(float(sm["log_out"][t].exp()), 2))) for t in o])
    dq = ty == "DNa02"; con = np.asarray(Wn[dq].multiply(1).toarray()); c2 = (con[:, :, None] * (M * om[:, None] - F * of_[:, None])[None]).mean(0); tt = np.stack([np.bincount(ti, c2[:, c]) for c in range(4)], 1); o = np.argsort(-np.abs(tt[:, 1]))[:8]; print("  DNa02 input change by type:", [(str(w.types[t]), tt[t].round(2).tolist()) for t in o], flush=True)
