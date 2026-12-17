"""Recipe-v2 gate (confirm-cause-PLAN.md run log, written before any v2 brain was measured): n_gate.py's gate on the brain in NPAT (default W{}),
plus (goal) steering cells with the goal cells held at a 30 Hz goal peak against the recorded heading x goal table (Mussells Pires 2024 Fig. 3f):
correlation >= 0.8 over the 8 x 8 cells' averages, and the left-minus-right steering difference across goal offsets within a factor 2 of the table's;
(steady without peak) no cell changing > 5 Hz without a heading peak. No held-out number is printed. usage: NPAT=... v_gate.py SEED ..."""
import sys; seeds = [int(x) for x in sys.argv[1:]]; sys.argv = [sys.argv[0], str(seeds[0])]
import math, json, os, re
from common import *
from h_compass import ph, epg, ty, w, pos
def TBL():
    src = open("runs/brain-audit/nav_numbers.py").read(); g = {}; exec(src[:src.index("return out") + len("return out")], g)
    A = [[x for x in q if x is not None] for q in g["Book"]("mussells_source.xlsx").rows("Fig_3f")[1:]]; A = np.array([q for q in A if len(q) == 3]); T = np.zeros((8, 8)); b = list(np.arange(-157.5, 180, 45))
    for hh, gg, v in A: T[b.index(hh), b.index(gg)] = v
    return T
from focus import leg_replay
m, p = build(4); legs = leg_replay(p, "active-24209-left"); sd = w.side; kl = w.table["class"].fillna("").to_numpy(str); HEAD = [2 * np.pi * (2 * k + .5) / 16 for k in range(8)]
COND = [(None, 0.), (45, 0.), (-45, 0.), (45, .135)]; FULL = [(h, a, s) for a, s in COND for h in HEAD]; bump = np.stack([50 * np.maximum(0, np.cos(ph - h)) for h, a, s in FULL], 1).astype(np.float32); out = {}
def run(hold, full, n=60, keep=40, legs_on=True):
    net = Batch(m, p, len(full), hold); net.step(np.tile(p.frame()[:, None], (1, len(full))), 80); acc = 0
    for j in range(n):
        leg = dict(zip(p.mech_pos, legs[j + 50])) if legs_on else None; r = net.step(np.stack([p.frame(s if isinstance(s, tuple) else (s, s), None if a is None else math.radians(a), leg_hz=leg) for h, a, s in full], 1))
        if j >= n - keep: acc = acc + r / keep
    return acc, net
for d in seeds:
    fit = json.load(open(f"runs/brain-audit/fit5/seed{d}.json"))["fit"]; plain = [(None, None, 0.), (None, None, .135), (None, 60, 0.), (None, -60, 0.)]
    m.load_state_dict(weights("runs/brain-audit/fit5/seed{}.pt", d)); F, _ = run(None, plain); m.load_state_dict(weights("runs/brain-audit/out/" + os.environ.get("NPAT", "W{}.pt"), d)); N, _ = run(None, plain); R, net = run((epg, bump), FULL)
    sw = lambda t, c, s=None: np.ptp(R[(np.char.startswith(ty, t)) & ((sd == s) if s else True)][:, 8 * c:8 * c + 8], 1).mean(); mx = lambda t, c, s: R[(ty == t) & (sd == s)][:, 8 * c:8 * c + 8].max(1).mean()
    up = {k: round(float(np.abs(N[q][:, :2] - F[q][:, :2]).mean()), 2) for k, q in dict(relay=kl == "ALPN", LH=np.char.startswith(ty, "LH"), MBON=np.char.startswith(ty, "MBON")).items()}
    lal = {s: round(float(N[(ty == "LAL138") & (sd == s), 2].mean() - N[(ty == "LAL138") & (sd == s), 0].mean()), 1) for s in ("left", "right")}; X = np.stack([p.frame((s, s), None if a is None else math.radians(a)) for h, a, s in FULL], 1)
    r1 = net.step(X, 400); r2 = net.step(X, 200); mv = int((np.abs(r2[:, :] - net.step(X, 4)).max(1) > 5).sum())
    o = dict(PFL3_swing=sw("PFL3", 0), PFNa_own=(mx("PFNa", 1, "left") + mx("PFNa", 2, "right")) / 2, PFNa_other=(mx("PFNa", 1, "right") + mx("PFNa", 2, "left")) / 2, hDK_smell_wind=sw("hDeltaK", 3) / max(sw("hDeltaK", 1), .1), PFG_smell_wind=sw("PFG", 3) / max(sw("PFG", 1), .1),
             FC2_swing=sw("FC2", 1), hDC_swing=sw("hDeltaC", 1), LAL138_rest=N[ty == "LAL138", 0].mean(), LAL138_wind_left=lal, DNa02_rest=N[ty == "DNa02", 0].mean(), moved_vs_fit5=up, unsettled=mv)
    ins = w.table.instance.fillna("").to_numpy(str); fc = np.flatnonzero(np.char.startswith(ty, "FC2") & (kl == "CX")); fph = np.array([((5.5 - 2 * int(re.search(r"_C(\d+)", ins[i])[1])) % 16) * 2 * np.pi / 16 for i in fc])
    GL = [(k, j) for k in range(8) for j in range(8)]; hb = np.stack([50 * np.maximum(0, np.cos(ph - HEAD[k])) for k, j in GL], 1); gb = np.stack([2 + 30 * np.maximum(0, np.cos(fph - HEAD[j])) for k, j in GL], 1)
    G, _ = run((torch.as_tensor(np.r_[np.asarray(epg), fc]), np.concatenate([hb, gb]).astype(np.float32)), [(None, None, 0.)] * 64, legs_on=False)
    TB = TBL(); pf = np.flatnonzero((ty == "PFL3") & ~np.char.endswith(ins, "irreg")); hp = np.array([pos[re.search(r"_([LR]\d)_", ins[i])[1]] * 2 * np.pi / 16 for i in pf]); sg = np.where(sd[pf] == "left", 1., -1.)
    def tab(h, g):
        x, y = ((h + 157.5) / 45) % 8, ((g + 157.5) / 45) % 8; i, j = int(x), int(y); a1, b1 = x - i, y - j; i1, j1 = (i + 1) % 8, (j + 1) % 8
        return TB[i, j] * (1 - a1) * (1 - b1) + TB[i1, j] * a1 * (1 - b1) + TB[i, j1] * (1 - a1) * b1 + TB[i1, j1] * a1 * b1
    deg = lambda x: math.degrees(math.remainder(x, 2 * math.pi))
    want = np.array([[tab(deg(sg[c] * (HEAD[k] - hp[c])), deg(sg[c] * (HEAD[j] - hp[c]))) for k, j in GL] for c in range(len(pf))]); got = G[pf]
    lr = lambda Z: np.array([np.mean([Z[sg == 1, n].mean() - Z[sg == -1, n].mean() for n, (k, j) in enumerate(GL) if (j - k) % 8 == dl]) for dl in range(8)])
    mdiff, wdiff = lr(got), lr(want)
    cor = float(np.corrcoef(got.ravel(), want.ravel())[0, 1]); amp = float(np.ptp(mdiff) / max(np.ptp(wdiff), 1e-6))
    net2 = Batch(m, p, 4); X4 = np.stack([p.frame((s, s), None if a is None else math.radians(a)) for a, s in ((None, 0.), (45, 0.), (90, 0.), (45, .135))], 1); net2.step(X4, 400); q1 = net2.step(X4, 200); mv0 = int((np.abs(q1 - net2.step(X4, 4)).max(1) > 5).sum())
    o_goal = dict(goal_corr=cor, goal_LR_size=amp, model_LR=np.round(mdiff, 1).tolist(), table_LR=np.round(wdiff, 1).tolist(), unsettled_no_peak=mv0)
    ok = dict(goal=cor >= .8 and .5 <= amp <= 2, steady_no_peak=mv0 == 0, PFL3=35 <= o["PFL3_swing"] <= 64, PFNa=25 <= o["PFNa_own"] <= 45 and o["PFNa_other"] <= 15, hDK=1.1 <= o["hDK_smell_wind"] <= 1.7, LAL138=18 <= o["LAL138_rest"] <= 44 and lal["right"] >= 4 and lal["left"] <= -4, DNa02=9 <= o["DNa02_rest"] <= 29, steady=mv == 0)
    o.update(o_goal); out[d] = dict(ok=ok, **o); print(d, "PASS" if all(ok.values()) else "FAIL", ok, {k: (round(float(v), 2) if not isinstance(v, (dict, list)) else v) for k, v in o.items()}, flush=True)
(OUT / ("v_gate_" + os.environ.get("NPAT", "W{}.pt").split("{")[0].replace("/", "_") + ".json")).write_text(json.dumps(out, default=float, indent=1))
