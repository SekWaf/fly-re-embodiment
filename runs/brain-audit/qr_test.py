"""quiet-relays-PLAN.md. Same steady-wind replay as tw_on.py. usage: qr_test.py OUT push|wake FILE...   (run through with_ring.py)
push: switch on +40 Hz, one at a time, each cell group on the way from UpWiN to the turn cells.   wake: give never-recorded central types the middle value of the recorded ones, then repeat the UpWiN and vinegar test."""
import sys; A_ = sys.argv[1:]; NAME_, MODE, FILES_ = A_[0], A_[1], A_[2:]; sys.argv = ["tw_on.py", NAME_]
src = open("runs/brain-audit/tw_on.py").read(); exec(src[:src.index("res = {};")])
WIN = {"0-333 ms": slice(0, 17), "333-1000 ms": slice(17, 50), "1-2 s": slice(50, 100)}; tn = np.array([str(t) for t in w.types]); ti = w.type_index
sup = w.table.superclass.fillna("").astype(str).to_numpy(); kls = w.table["class"].fillna("").astype(str).to_numpy()
has = lambda *P: np.array([any(t == q or t.startswith(q + "_") for q in P) for t in tn])
RECORDED = has("LAL138", "PFNa", "CL249", "APL", "DPM", *["LH" + k for k in "AD1a4 AD1b1 AD1b2 AV4a1 AV6a1 PD2a2 PD2b1 PV4a7 PV4b2 PV5a1 PV5b1 PV5b2 PV5c1 PV5c2 PV5c3".split()])
in_ = lambda q: np.isin(np.arange(len(tn)), ti[q]); CEN = in_((sup == "cb_intrinsic") & (kls == "")) & ~RECORDED & ~in_(kls != "")
VN = np.flatnonzero(in_((sup == "vnc_intrinsic") & (kls == "")) & ~CEN); VNC = np.isin(np.arange(len(tn)), np.random.default_rng(0).choice(VN, min(CEN.sum(), len(VN)), replace=False))
cen = np.flatnonzero(CEN[ti]); g0 = np.random.default_rng(1); RND = g0.choice(cen, 14, replace=False)
grp = lambda *q: np.flatnonzero(np.isin(ty, q)); pf = lambda *q: np.flatnonzero(np.array([t.startswith(q) for t in ty]))
PUSH = {"UpWiN": U, "SMP108": grp("SMP108"), "FB6D": pf("FB6D"), "hDeltaC": pf("hDeltaC"), "hDeltaB+D+E": pf("hDeltaB", "hDeltaD", "hDeltaE"), "random 14": RND}
print("never-recorded central types", int(CEN.sum()), "cells", len(cen), "| cord control types", int(VNC.sum()), "|", {k: len(v) for k, v in PUSH.items()}, flush=True)
MODS = {"as fitted": None} if MODE == "push" else {"rest +5": (CEN, 5., 1.), "gain x1.5": (CEN, 0., 1.5), "both": (CEN, 5., 1.5), "both, cord cells": (VNC, 5., 1.5)}
KEYS = ("nothing", *PUSH) if MODE == "push" else ("nothing", "UpWiN", "random 14", "vinegar"); res = {}
for f in FILES_:
    lab = f.split("/")[-1][:-3]; base = torch.load(f, map_location="cpu", weights_only=True); res[lab] = {}
    for mod, q0 in MODS.items():
        d0 = {k: v.clone() for k, v in base.items()}
        if q0 is not None: i = torch.as_tensor(np.flatnonzero(q0[0])); d0["bias"][i] += q0[1]; d0["log_gain"][i] += math.log(q0[2])
        m.load_state_dict(d0); D = {k: [] for k in KEYS}; Wt = {k: [] for k in KEYS}; rest = 0
        for a, b in CUT:
            net = common.Batch(m, p, b - a, (e, pk[:, a:b])); net.step(np.tile(p.frame()[:, None], (1, b - a)), 80); R0 = 0
            for j in range(100):
                r = net.step(UN[0.][j][:, a:b]); R0 = R0 + r / 25 if j >= 75 else R0
            rest = rest + R0.mean(1) / len(CUT)
            for k in KEYS:
                q = copy.copy(net); s = .135 if k == "vinegar" else 0.; c = PUSH.get(k)
                if c is not None: q.hold = (np.r_[e, c], np.concatenate([pk[:, a:b], np.minimum(R0[c] + 40, 200)]))
                z = [rec(q.step(UN[s][j][:, a:b])) for j in range(100, 200)]; D[k].append(np.stack([x for x, _ in z])); Wt[k].append(np.stack([x for _, x in z]))
        D = {k: np.concatenate(v, -1) for k, v in D.items()}; Wt = {k: np.concatenate(v, -1) for k, v in Wt.items()}; T = {k: 4 * v[:, 0] + v[:, 1] for k, v in D.items()}
        o = {"level": dict(central_silent=float((rest[cen] < .5).mean()), central_mean=float(rest[cen].mean()), over100=int((rest > 100).sum()), dna02=float(rest[ty == "DNa02"].mean()))}
        for k in KEYS:
            o[k] = {nm: dict(toward=side(T[k][q].mean(0)).mean(0).tolist(), caused=side((T[k] - T["nothing"])[q].mean(0)).mean(0).tolist(), per_heading=side((T[k] - T["nothing"])[q].mean(0)).mean(1).tolist(), pfl3=side(D[k][q, 2].mean(0)).mean(0).tolist()) for nm, q in WIN.items()}
            o[k]["watch"] = {nm: [round(float(Wt[k][q, i].mean()), 1) for q in WIN.values()] for i, nm in enumerate(WATCH) if not nm.startswith("wind")}
            print(lab, mod, "|", k, "| caused", [round(float(np.mean(o[k][nm]["caused"])), 2) for nm in WIN], "| total 45/90/120", np.round(o[k]["1-2 s"]["toward"], 1).tolist(), "| max heading", round(float(np.abs(o[k]["0-333 ms"]["per_heading"]).max()), 1), "|", {x: y[0] for x, y in o[k]["watch"].items()}, flush=True)
        print(lab, mod, "LEVEL", o["level"], flush=True); res[lab][mod] = o; (OUT / f"{NAME_}.json").write_text(json.dumps(res, indent=1))
print("QR DONE", flush=True)
