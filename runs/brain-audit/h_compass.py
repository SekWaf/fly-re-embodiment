"""signal-audit-PLAN.md part H: clamp a heading peak into the compass cells; does the repaired brain then turn into the wind when it smells? usage: h_compass.py LABEL=FILE ..."""
import sys, math, json, re
from common import *
from focus import leg_replay
from fly_reembodiment.brain.ratemodel import load_wiring
from fly_reembodiment.brain.compass import _ring_order
w = load_wiring("left_orns+even"); ins = w.table.instance.fillna("").to_numpy(str); ty = w.table.type.fillna("").to_numpy(str)
W = abs(w.W).tocsr(); epg = np.flatnonzero(ty == "EPG"); pen = np.flatnonzero(np.char.startswith(ty, "PEN"))
glom = np.array([re.search(r"_([LR]\d)", ins[i])[1] for i in epg]); names = sorted(set(glom)); M = np.array([glom == g for g in names], float)
def graph():
    pre = np.zeros(len(ty)); a = W[epg][:, pen].toarray(); b = W[pen][:, epg].toarray(); c = W[epg][:, epg].toarray()
    return M @ (b.T @ a.T).T @ M.T + M @ c @ M.T   # symmetrised in _ring_order, so row/column direction does not matter
ring = [names[i] for i in _ring_order(graph())]; pos = {g: k for k, g in enumerate(ring)}; ph = np.array([2 * np.pi * pos[g] / len(ring) for g in glom])
print("ring order", ring)
H = [2 * np.pi * k / 8 for k in range(8)]; ANG = (45, -45, 90, -90); perm = np.random.default_rng(0).permutation(len(epg))
def bump(h, peak): return peak * np.maximum(0, np.cos(ph - h))
if __name__ == "__main__" and len(sys.argv) > 1:
    m, p = build(4); legs = leg_replay(p, "active-24209-left"); typ, side = p.typ, p.side; out = {}
    COND = [(a, s) for s in (0., .135) for a in ANG]
    f = lambda acc, t, i: acc[(typ == t) & (side == "left"), i].mean() - acc[(typ == t) & (side == "right"), i].mean()
    for arg in sys.argv[1:]:
        lab, file = arg.split("=", 1); m.load_state_dict(torch.load(file, map_location="cpu", weights_only=True)); out[lab] = {}
        for arm, peak in (("none", 0), ("bump", 50), ("shuffled", 50), ("bump", 100), ("shuffled", 100)):
            hs = [None] if arm == "none" else H; full = [(h, a, s) for h in hs for a, s in COND]
            hold = None if arm == "none" else (epg, np.stack([bump(h, peak)[perm] if arm == "shuffled" else bump(h, peak) for h, a, s in full], 1))
            net = Batch(m, p, len(full), hold); net.step(np.tile(p.frame()[:, None], (1, len(full))), 80); acc = 0
            for j in range(60):
                leg = dict(zip(p.mech_pos, legs[j + 50])); r = net.step(np.stack([p.frame((s, s), math.radians(a), leg_hz=leg) for h, a, s in full], 1))
                if j >= 20: acc = acc + r / 40
            yaw = np.array([4 * f(acc, "DNa02", i) + f(acc, "DNa01", i) for i in range(len(full))]).reshape(len(hs), 2, 4)
            t = {f"{a} {n}": (yaw[:, s, k] - yaw[:, s, k + 1]) / 2 for k, a in ((0, 45), (2, 90)) for s, n in ((0, "clean"), (1, "smell"))}
            tune = {c: [round(float(v), 2) for v in (lambda R: (np.ptp(R.mean(2), 1).mean(), R.mean()))(acc[np.char.startswith(ty, c)].reshape(-1, len(hs), 8))] for c in ("EPG", "PEN", "Delta7", "PFNd", "PFNa", "PFNv", "hDeltaC", "hDeltaB", "FC2", "PFL3", "PFL2", "FB5A")}
            out[lab][f"{arm}{peak}"] = dict(turn={k: dict(mean=float(v.mean()), by_heading=v.round(1).tolist()) for k, v in t.items()}, heading_swing=np.ptp(yaw, 0).mean().item(), heading_tuning_and_mean=tune)
            print(lab, arm, peak, {k: round(float(v.mean()), 1) for k, v in t.items()}, "order swing over headings %.1f" % np.ptp(yaw, 0).mean(), tune, flush=True)
            (OUT / ("h_compass_" + "_".join(out) + ".json")).write_text(json.dumps(out, indent=1))
