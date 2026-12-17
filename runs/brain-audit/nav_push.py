"""nav-fit-PLAN.md second check: steering cells (PFL3) of one side +40 Hz, clean air, walking legs; does the turn order match the recorded 40 +- 16 deg/s?
PFL3 cells cross over, so a push on the left-bodied cells should turn the fly right. Positive = the expected direction. usage: nav_push.py LABEL=FILE ..."""
import sys, json
from common import *
from focus import leg_replay
m, p = build(4); legs = leg_replay(p, "active-24209-left"); typ, side = p.typ, p.side; out = {}; c = np.flatnonzero(typ == "PFL3"); print("PFL3 cells", [(s, int((side[c] == s).sum())) for s in ("left", "right")])
def run(hold, n):
    net = Batch(m, p, n, hold); net.step(np.tile(p.frame()[:, None], (1, n)), 80); acc = 0
    for j in range(50):
        r = net.step(np.tile(p.frame(leg_hz=dict(zip(p.mech_pos, legs[j + 50])))[:, None], (1, n)))
        if j >= 20: acc = acc + r / 30
    return acc
f = lambda a, t, i: a[(typ == t) & (side == "left"), i].mean() - a[(typ == t) & (side == "right"), i].mean()
yaw = lambda a, i: 4 * f(a, "DNa02", i) + f(a, "DNa01", i)   # + = left
for arg in sys.argv[1:]:
    lab, file = arg.split("=", 1); m.load_state_dict(torch.load(file, map_location="cpu", weights_only=True)); b = run(None, 1)[:, 0]
    h = np.stack([b[c] + 40 * (side[c] == s) for s in ("left", "right")] + [b[c]], 1); r = run((c, h), 3)
    out[lab] = dict(expected_direction=float((yaw(r, 1) - yaw(r, 0)) / 2), left_push=float(yaw(r, 0)), right_push=float(yaw(r, 1)), held_only=float(yaw(r, 2)), pfl3_base=float(b[c].mean()))
    print(lab, {k: round(v, 1) for k, v in out[lab].items()}, flush=True); (OUT / "nav_push.json").write_text(json.dumps(out, indent=1))
