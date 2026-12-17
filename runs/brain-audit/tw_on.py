"""turn-starter-PLAN.md, rerun: steady wind first, then switch something on and follow the turn order from the first 20 ms. Run through with_ring.py. usage: tw_on.py OUT FILE..."""
import sys; NAME, LIST = sys.argv[1], sys.argv[2:]; sys.argv = ["s3_swap.py", "", "", "x"]
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
import copy, common
AN = (45, -45, 90, -90, 120, -120, None); COL = [(h, a) for h in H for a in AN]; n = len(COL); CUT = [(a, a + 14) for a in range(0, n, 14)]; pk = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a in COL], 1).astype(np.float32); e = np.asarray(epg)
U = np.flatnonzero(np.isin(ty, ["SMP353", "SMP354", "SMP355", "SMP356"])); CT = [np.flatnonzero(np.isin(ty, q)) for q in (["SMP525", "SMP306", "SMP348", "SMP236"], ["SMP250", "SMP022", "SMP194", "SMP024"])]; assert [len(c) for c in CT] == [14, 14]
L = len(legs); print("leg frames available", L, flush=True); fr = lambda s, j: np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=dict(zip(p.mech_pos, legs[j % L]))) for h, a in COL], 1)
UN = {0.: [fr(0., j) for j in range(200)], .135: [None] * 100 + [fr(.135, j) for j in range(100, 200)]}
pick = {(t, s): np.flatnonzero((ty == t) & (sd == s)) for t in ("DNa02", "DNa01", "PFL3") for s in ("left", "right")}
WATCH = {"UpWiN": U, "SMP108": np.flatnonzero(ty == "SMP108"), "FB6D": np.flatnonzero(ty == "FB6D"), "wind E left": p.jo["E", "left"], "wind E right": p.jo["E", "right"], "wind C left": p.jo["C", "left"], "wind C right": p.jo["C", "right"], "smell left": p.groups["orn_left"], "smell right": p.groups["orn_right"]}
def rec(r): return np.stack([r[pick[t, "left"]].mean(0) - r[pick[t, "right"]].mean(0) for t in ("DNa02", "DNa01", "PFL3")]), np.stack([r[c].mean(0) for c in WATCH.values()])
def side(x):   # (..., 56) -> (..., headings, wind 45/90/120): left wind minus right wind, halved
    y = x.reshape(x.shape[:-1] + (8, 7)); return np.stack([(y[..., 2 * i] - y[..., 2 * i + 1]) / 2 for i in range(3)], -1)
res = {}; WIN = {"0-333 ms": slice(0, 17), "333-1000 ms": slice(17, 50), "1-2 s": slice(50, 100)}; KEYS = ("nothing", "UpWiN", "control 1", "control 2", "vinegar")
for f in LIST:
    lab = f.split("/")[-1][:-3]; m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); D = {k: [] for k in KEYS}; Wt = {k: [] for k in KEYS}
    for a, b in CUT:
        net = common.Batch(m, p, b - a, (e, pk[:, a:b])); net.step(np.tile(p.frame()[:, None], (1, b - a)), 80); R0 = 0
        for j in range(100):
            r = net.step(UN[0.][j][:, a:b]); R0 = R0 + r / 25 if j >= 75 else R0
        for k in KEYS:
            q = copy.copy(net); s = .135 if k == "vinegar" else 0.; c = {"UpWiN": U, "control 1": CT[0], "control 2": CT[1]}.get(k)
            if c is not None: q.hold = (np.r_[e, c], np.concatenate([pk[:, a:b], np.minimum(R0[c] + 40, 200)]))
            z = [rec(q.step(UN[s][j][:, a:b])) for j in range(100, 200)]; D[k].append(np.stack([x for x, _ in z])); Wt[k].append(np.stack([x for _, x in z]))
    D = {k: np.concatenate(v, -1) for k, v in D.items()}; Wt = {k: np.concatenate(v, -1) for k, v in Wt.items()}; T = {k: 4 * v[:, 0] + v[:, 1] for k, v in D.items()}; o = {}
    for k in KEYS:
        o[k] = {}
        for nm, q in WIN.items():
            d = (T[k] - T["nothing"])[q].mean(0); o[k][nm] = dict(toward=side(T[k][q].mean(0)).mean(0).tolist(), caused=side(d).mean(0).tolist(), per_heading=side(d).mean(1).tolist(), pfl3=side(D[k][q, 2].mean(0)).mean(0).tolist(), dna02=side(D[k][q, 0].mean(0)).mean(0).tolist(), no_wind_caused=float(d.reshape(8, 7)[:, 6].mean()))
        o[k]["watch"] = {nm: [round(float(Wt[k][q, i].mean()), 1) for q in WIN.values()] for i, nm in enumerate(WATCH)}; o[k]["wind_input"] = {nm: Wt[k][50:, i].mean(0).reshape(8, 7).mean(0).round(1).tolist() for i, nm in enumerate(WATCH) if nm.startswith("wind")}
        print(lab, k, "| caused toward wind, mean over 45/90/120:", {nm: round(float(np.mean(o[k][nm]["caused"])), 2) for nm in WIN}, "| total toward wind", {nm: np.round(o[k][nm]["toward"], 1).tolist() for nm in WIN}, "| per heading first 333 ms", np.round(o[k]["0-333 ms"]["per_heading"], 1).tolist(), "| cells", {x: y for x, y in o[k]["watch"].items() if not x.startswith("wind")}, flush=True)
    print(lab, "wind cells by wind 45 -45 90 -90 120 -120 none", o["nothing"]["wind_input"], "| PFL3 side in wind", np.round(o["nothing"]["1-2 s"]["pfl3"], 1).tolist(), "with vinegar", np.round(o["vinegar"]["1-2 s"]["pfl3"], 1).tolist(), flush=True)
    res[lab] = o; (OUT / f"{NAME}.json").write_text(json.dumps(res, indent=1))
