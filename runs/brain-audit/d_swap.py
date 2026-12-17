"""Plan part D: force one layer's cells in one brain to the rates they have in the other brain; do the turn cells follow?
Layers by fewest steps (>=1% of input) from wind cells or to DNa02, as in c_read. Fly held still, legs replayed, wind 45/-45 + vinegar vs vinegar alone."""
import sys, math, json
from common import *
from focus import leg_replay
from c_read import Lw, Ls, back, tn, tcode, typ, side, E, carry
m, p = build(4); legs = leg_replay(p, "active-24209-left"); L = np.minimum(Ls, Lw)
COND = [(None, 0.), (None, .135), (45, .135), (-45, .135), (90, .135), (-90, .135), (45, 0.), (-45, 0.)]
isin = np.zeros(len(typ), bool); isin[p.inputs] = True
c = carry(E["T"]["both90"]) | carry(E["T"]["side90"])
SETS = {"wind relays (1 step from wind cells)": (Lw == 1), "smell relays (1 step from smell cells)": (Ls == 1), "2 steps from wind cells": (Lw == 2) & (back > 1),
        "2 steps from turn cells": (back == 2), "direct inputs of the turn cells": (back == 1)}
def run(hold=None):
    net = Batch(m, p, len(COND)); X0 = np.tile(p.frame()[:, None], (1, len(COND))); net.step(X0, 80); net.hold = hold; acc = 0
    for j in range(45):
        leg = dict(zip(p.mech_pos, legs[j + 50])); X = np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=leg) for a, s in COND], 1)
        r = net.step(X); acc = acc + r / 25 if j >= 20 else acc
    return acc
def yaw(R):
    f = lambda t, i: R[(typ == t) & (side == "left"), i].mean() - R[(typ == t) & (side == "right"), i].mean()
    y = [4 * f("DNa02", i) + f("DNa01", i) for i in range(len(COND))]
    return dict(wind45=(y[2] - y[3]) / 2, wind90=(y[4] - y[5]) / 2, clean45=(y[6] - y[7]) / 2)
mirror = [0, 1, 3, 2, 5, 4, 7, 6]; rows = []
for d in SEEDS:
    full = {}
    for b in "RT": m.load_state_dict(weights(b, d)); full[b] = run(); rows.append(dict(donor=d, brain=b, forced="nothing", **yaw(full[b])))
    for host, giver in (("R", "T"), ("T", "R")):
        m.load_state_dict(weights(host, d))
        for k, q in SETS.items():
            cells = np.flatnonzero(q[tcode] & ~isin & (typ != "DNa02") & (typ != "DNa01"))
            rows.append(dict(donor=d, brain=host, forced=f"{k} <- {giver} ({len(cells)} cells)", **yaw(run((cells, full[giver][cells])))))
            if host == "R": rows.append(dict(donor=d, brain=host, forced=f"{k} <- {giver} MIRRORED wind", **yaw(run((cells, full[giver][cells][:, mirror])))))
    (OUT / "d_swap.json").write_text(json.dumps(rows, default=float)); print(d, flush=True)
import pandas as pd; t = pd.DataFrame(rows); print(t.groupby(["brain", "forced"], sort=False)[["wind45", "wind90", "clean45"]].agg(["mean", "std"]).round(1).to_string())
