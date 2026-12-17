"""signal-audit-PLAN.md part I: push one cell type on one side by 20 Hz; how far does the turn order move? usage: i_drive.py LABEL=FILE ..."""
import sys, json
from common import *
from focus import leg_replay
from fly_reembodiment.brain.ratemodel import load_wiring
w = load_wiring("left_orns+even"); ty = w.table.type.fillna("").to_numpy(str); sd = w.side; A = abs(w.W).tocsr()
d2 = np.flatnonzero(ty == "DNa02"); row = np.asarray(A[d2].sum(0)).ravel(); col = np.asarray(A[:, d2].sum(1)).ravel()
# W orientation: DNa02 gets from LAL types; the inputs are whichever direction contains PFL3 (PFL3 -> DNa02 is published)
inp = row if row[ty == "PFL3"].sum() > col[ty == "PFL3"].sum() else col; print("PFL3 in/out weight", row[ty == "PFL3"].sum(), col[ty == "PFL3"].sum(), "total", inp.sum())
import pandas as pd; top = pd.Series(inp).groupby(ty).sum().sort_values(ascending=False); top = [t for t in top.index if t and t != "DNa02"][:12]
T = list(dict.fromkeys(["PFL3", "DNa03", "LAL138"] + top)); print("share of DNa02 input", {t: round(float(inp[ty == t].sum() / inp.sum()), 3) for t in T}); T = [t for t in T if ((ty == t) & (sd == "left")).any() and ((ty == t) & (sd == "right")).any()]
if __name__ == "__main__":
    m, p = build(4); legs = leg_replay(p, "active-24209-left"); out = {}; typ, side = p.typ, p.side
    def run(hold, n):
        net = Batch(m, p, n, hold); net.step(np.tile(p.frame()[:, None], (1, n)), 80); acc = 0
        for j in range(50):
            x = p.frame((.135, .135), None, leg_hz=dict(zip(p.mech_pos, legs[j + 50]))); r = net.step(np.tile(x[:, None], (1, n)))
            if j >= 20: acc = acc + r / 30
        return acc
    f = lambda acc, t, i: acc[(typ == t) & (side == "left"), i].mean() - acc[(typ == t) & (side == "right"), i].mean()
    yaw = lambda acc, i: 4 * f(acc, "DNa02", i) + f(acc, "DNa01", i)
    for arg in sys.argv[1:]:
        lab, file = arg.split("=", 1); m.load_state_dict(torch.load(file, map_location="cpu", weights_only=True)); base = run(None, 1)[:, 0]; out[lab] = {}
        for t in T:
            c = np.flatnonzero(ty == t); h = np.stack([base[c] + 20 * (sd[c] == s) for s in ("left", "right")], 1); r = run((c, h), 2)
            q = lambda i: [round(float(r[(typ == "DNa02") & (side == s), i].mean() - base[(typ == "DNa02") & (side == s)].mean()), 1) for s in ("left", "right")]
            out[lab][t] = dict(turn=float((yaw(r, 0) - yaw(r, 1)) / 2), dna02_leftpush=q(0), dna02_rightpush=q(1))
        print(lab, {t: round(v["turn"], 1) for t, v in out[lab].items()}, flush=True); (OUT / "i_drive.json").write_text(json.dumps(out, indent=1))
