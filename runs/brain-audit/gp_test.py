"""smell-wind-trace-PLAN.md, second cause test: silence goal-cell groups. usage (through with_ring.py): gp_test.py OUT FILE..."""
import sys; NAME_, FILES_ = sys.argv[1], sys.argv[2:]; sys.argv = ["tw_on.py", NAME_]
src = open("runs/brain-audit/tw_on.py").read(); exec(src[:src.index("res = {};")])
WIN = {"0-340 ms": slice(0, 17), "340-1000 ms": slice(17, 50), "1-2 s": slice(50, 100)}; MB = json.load(open(OUT / "mb_numbers.json"))
sup = w.table.superclass.fillna("").astype(str).to_numpy(); kls = w.table["class"].fillna("").astype(str).to_numpy()
mb = np.concatenate([np.flatnonzero(ty == k) for k in MB]); rest_, up_ = (np.array([MB[ty[i]][q] for i in mb]) for q in ("rest", "acv")); ad = np.flatnonzero((ty == "LHAD1b2") | np.char.startswith(ty, "LHAD1b2_"))
rnd = np.random.default_rng(2).choice(np.flatnonzero((sup == "cb_intrinsic") & (kls == "")), len(mb), replace=False)
print("MBON cells", {k: int((ty == k).sum()) for k in MB}, "AD1b2", len(ad), "random types", ty[rnd].tolist(), flush=True)
tyu = ty.astype("U40"); fb = np.flatnonzero(np.isin(tyu, ["FC2B", "hDeltaH"])); fa = np.flatnonzero(tyu == "FC2A"); f3 = np.random.default_rng(3).choice(np.flatnonzero(np.char.startswith(tyu, "FC3")), len(fb), replace=False); print("silenced", len(fb), len(fa), len(f3), flush=True)
ARMS = {"FC2B+hDeltaH off": (fb, False), "FC2A off": (fa, False), "FC3 off": (f3, False)}; res = {}
WATCH2 = {"FC2A": fa, "FC2B": np.flatnonzero(tyu == "FC2B"), "hDeltaH": np.flatnonzero(tyu == "hDeltaH"), "FC3": f3, "PFL3": np.flatnonzero(tyu == "PFL3"), "DNa02": np.flatnonzero(tyu == "DNa02")}
def watch(r): return np.stack([r[c].mean(0) for c in WATCH2.values()])
def hold(a, b, c, plus, base=None):   # cells held from the start; AD1b2 only in vinegar
    I, X = [e], [pk[:, a:b]]
    if c is not None: I.append(c); X.append(np.zeros((len(c), b - a)))
    if base is not None: I.append(ad); X.append(np.minimum(base + 18.7, 200))
    return np.concatenate(I), np.concatenate(X).astype(np.float32)
for f in FILES_:
    lab = f.split("/")[-1][:-3]; m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); res[lab] = {}
    for arm, (c, useAD) in ARMS.items():
        D = [[], []]; Wt = [[], []]
        for a, b in CUT:
            net = common.Batch(m, p, b - a, hold(a, b, c, 0)); net.step(np.tile(p.frame()[:, None], (1, b - a)), 80); R0 = 0
            for j in range(100):
                r = net.step(UN[0.][j][:, a:b]); R0 = R0 + r[ad] / 25 if j >= 75 else R0
            for i, s in enumerate((0., .135)):
                q = copy.copy(net); q.hold = hold(a, b, c, i, R0 if (useAD and i) else None); z = [(lambda r: (rec(r)[0], watch(r)))(q.step(UN[s][j][:, a:b])) for j in range(100, 200)]
                D[i].append(np.stack([x for x, _ in z])); Wt[i].append(np.stack([x for _, x in z]))
        D = [np.concatenate(v, -1) for v in D]; Wt = [np.concatenate(v, -1) for v in Wt]; T = [4 * v[:, 0] + v[:, 1] for v in D]; o = {}
        for nm, q in WIN.items():
            cl, sm = (side(t[q].mean(0)) for t in T); raw = (T[1] - T[0])[q].mean(0).reshape(8, 7).mean(0)
            o[nm] = dict(X=float((sm - cl).mean()), clean=float(cl.mean()), smelly=float(sm.mean()), X_by_wind=(sm - cl).mean(0).tolist(), X_by_heading=(sm - cl).mean(1).tolist(), raw_left_right_winds=raw.tolist(), pfl3=float((side(D[1][q, 2].mean(0)) - side(D[0][q, 2].mean(0))).mean()))
        o["cells"] = {k: [round(float(Wt[i][17:50, n_].mean()), 1) for i in (0, 1)] for n_, k in enumerate(WATCH2)}; res[lab][arm] = o
        print(lab, arm, "| X", [round(o[k]["X"], 2) for k in WIN], "| clean, vinegar", [round(o["340-1000 ms"][k], 1) for k in ("clean", "smelly")], "| raw change, wind 45 -45 90 -90 120 -120 none", np.round(o["340-1000 ms"]["raw_left_right_winds"], 1).tolist(), "| largest at one heading", round(float(np.abs(o["340-1000 ms"]["X_by_heading"]).max()), 1), "|", o["cells"], flush=True); (OUT / f"{NAME_}.json").write_text(json.dumps(res, indent=1))
print("GP DONE", flush=True)
