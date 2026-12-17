"""nav-fit-PLAN.md calibration gate, measured in the whole brain (no held-out number is printed). usage: n_gate.py SEED ..."""
import sys; seeds = [int(x) for x in sys.argv[1:]]; sys.argv = [sys.argv[0], str(seeds[0])]
import math, json
from common import *
from h_compass import ph, epg, ty, w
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
    m.load_state_dict(weights("runs/brain-audit/fit5/seed{}.pt", d)); F, _ = run(None, plain); m.load_state_dict(weights("runs/brain-audit/out/N{}.pt", d)); N, _ = run(None, plain); R, net = run((epg, bump), FULL)
    sw = lambda t, c, s=None: np.ptp(R[(np.char.startswith(ty, t)) & ((sd == s) if s else True)][:, 8 * c:8 * c + 8], 1).mean(); mx = lambda t, c, s: R[(ty == t) & (sd == s)][:, 8 * c:8 * c + 8].max(1).mean()
    up = {k: round(float(np.abs(N[q][:, :2] - F[q][:, :2]).mean()), 2) for k, q in dict(relay=kl == "ALPN", LH=np.char.startswith(ty, "LH"), MBON=np.char.startswith(ty, "MBON")).items()}
    lal = {s: round(float(N[(ty == "LAL138") & (sd == s), 2].mean() - N[(ty == "LAL138") & (sd == s), 0].mean()), 1) for s in ("left", "right")}; X = np.stack([p.frame((s, s), None if a is None else math.radians(a)) for h, a, s in FULL], 1)
    r1 = net.step(X, 400); r2 = net.step(X, 200); mv = int((np.abs(r2[:, :] - net.step(X, 4)).max(1) > 5).sum())
    o = dict(PFL3_swing=sw("PFL3", 0), PFNa_own=(mx("PFNa", 1, "left") + mx("PFNa", 2, "right")) / 2, PFNa_other=(mx("PFNa", 1, "right") + mx("PFNa", 2, "left")) / 2, hDK_smell_wind=sw("hDeltaK", 3) / max(sw("hDeltaK", 1), .1), PFG_smell_wind=sw("PFG", 3) / max(sw("PFG", 1), .1),
             FC2_swing=sw("FC2", 1), hDC_swing=sw("hDeltaC", 1), LAL138_rest=N[ty == "LAL138", 0].mean(), LAL138_wind_left=lal, DNa02_rest=N[ty == "DNa02", 0].mean(), moved_vs_fit5=up, unsettled=mv)
    ok = dict(PFL3=35 <= o["PFL3_swing"] <= 64, PFNa=25 <= o["PFNa_own"] <= 45 and o["PFNa_other"] <= 15, hDK=1.1 <= o["hDK_smell_wind"] <= 1.7, LAL138=18 <= o["LAL138_rest"] <= 44 and lal["right"] >= 4 and lal["left"] <= -4, DNa02=9 <= o["DNa02_rest"] <= 29, steady=mv == 0)
    out[d] = dict(ok=ok, **o); print(d, "PASS" if all(ok.values()) else "FAIL", ok, {k: (round(float(v), 2) if not isinstance(v, dict) else v) for k, v in o.items()}, flush=True)
(OUT / "n_gate.json").write_text(json.dumps(out, default=float, indent=1))
