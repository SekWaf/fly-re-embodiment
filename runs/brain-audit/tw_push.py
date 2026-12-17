"""turn-starter-PLAN.md: switch on UpWiNs in clean wind; does the fly turn into the wind? Run through with_ring.py. usage: tw_push.py OUT FILE..."""
import sys; NAME, LIST = sys.argv[1], sys.argv[2:]; sys.argv = ["s3_swap.py", "", "", "x"]
src = open("runs/brain-audit/s3_swap.py").read(); exec(src[:src.index("G = 0\n")].replace('SRC, HOST, NAME = sys.argv[1].split(","), sys.argv[2].split(","), sys.argv[3]; sys.argv', "sys.argv"))
AN = (45, -45, 90, -90, 135, -135); COL = [(h, a) for h in H for a in AN]; n = len(COL); pk = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a in COL], 1); U1 = np.flatnonzero(np.isin(ty, ["SMP353", "SMP354"])); U2 = np.flatnonzero(np.isin(ty, ["SMP353", "SMP354", "SMP355", "SMP356"]))
outc = np.asarray(abs(w.W).sum(0)).ravel(); pool = [t for t in np.unique(ty[np.char.startswith(ty, "SMP")]) if t not in ("SMP353", "SMP354", "SMP355", "SMP356", "SMP108")]; g = np.random.default_rng(0)
def draw():   # whole types with the same cell counts per side (1, 3, 2, 1) and output contacts within a factor 1.5
    q = []
    for t in ("SMP353", "SMP354", "SMP355", "SMP356"):
        k, o = (ty == t).sum(), outc[ty == t].mean(); c = [x for x in pool if abs((ty == x).sum() - k) <= (1 if k > 2 else 0) and o / 1.5 < outc[ty == x].mean() < o * 1.5 and x not in q]; q.append(str(g.choice(c)))
    return q
CT = [draw() for _ in range(3)]; ctl = [np.flatnonzero(np.isin(ty, q)) for q in CT]; print("UpWiN cells", len(U1), len(U2), "controls", CT, [len(c) for c in ctl]); dn = np.array([t.startswith(("DNa", "DNb", "DNp", "DNg")) for t in ty]); frame = lambda s: [np.stack([p.frame((s, s), math.radians(a), leg_hz=dict(zip(p.mech_pos, legs[j + 50]))) for h, a in COL], 1) for j in range(60)]; FR = {0.: frame(0.), .135: frame(.135)}
import common
def go(hold, s=0.):
    net = common.Batch(m, p, n, hold); net.step(np.tile(p.frame()[:, None], (1, n)), 80); R = 0
    for j in range(60): r = net.step(FR[s][j]); R = R + r / 40 if j >= 20 else R
    return R
def toward(R, t=None):
    f = lambda t: R[(ty == t) & (sd == "left")].mean(0) - R[(ty == t) & (sd == "right")].mean(0); y = (4 * f("DNa02") + f("DNa01") if t is None else f(t)).reshape(8, 6).mean(0); return np.array([(y[0] - y[1]) / 2, (y[2] - y[3]) / 2, (y[4] - y[5]) / 2])
res = {}
for f in LIST:
    lab = f.split("/")[-1][:-3]; m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)); R0 = go((epg, pk)); T0 = toward(R0); A = {}; e = np.asarray(epg)
    for nm, c, up in [("UpWiN named +40", U1, 40), ("UpWiN wide +40", U2, 40)] + [(f"control {i + 1} +40", c, 40) for i, c in enumerate(ctl)] + [("UpWiN wide +100", U2, 100)]: A[nm] = go((np.r_[e, c], np.concatenate([pk, np.minimum(R0[c] + up, 200)])))
    A["vinegar"] = go((epg, pk), .135); o = {"nothing": T0.tolist()}
    for nm, R in A.items():
        d = toward(R) - T0; T = [t for t in np.unique(ty[dn]) if ((ty == t) & (sd == "left")).any() and ((ty == t) & (sd == "right")).any()]; v = np.array([(toward(R, t) - toward(R0, t)).mean() for t in T]); k = np.argsort(-abs(v))[:5]; o[nm] = dict(caused=d.tolist(), mean=float(d.mean()), top=[(str(T[i]), round(float(v[i]), 1)) for i in k], upwin=float(R[U2].mean())); print(lab, nm, "turn toward wind caused", round(float(d.mean()), 2), d.round(1).tolist(), "| UpWiN Hz", round(float(R0[U2].mean()), 1), "->", round(float(R[U2].mean()), 1), "| descending cells changing most", o[nm]["top"], flush=True)
    res[lab] = o; (OUT / f"{NAME}.json").write_text(json.dumps(res, indent=1))
