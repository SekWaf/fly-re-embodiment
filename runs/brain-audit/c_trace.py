"""Plan part C: every cell's rate, fly held still, smell x wind direction, replayed leg sensors."""
import math, sys, time
from common import *
from focus import leg_replay
ANG = [None, 0, 45, -45, 90, -90, 135, -135, 166, -166, 180]
COND = [(a, s) for s in (0.0, 0.135) for a in ANG]
if __name__ == "__main__":
    m, p = build(); legs = leg_replay(p, "active-24209-left")
    for b in "RT":
        for d in SEEDS:
            f = OUT / f"c_{b}{d}.npy"
            if f.exists(): continue
            t = time.time(); m.load_state_dict(weights(b, d)); net = Batch(m, p, len(COND))
            net.step(np.tile(p.frame()[:, None], (1, len(COND))), 80); acc = 0
            for j in range(60):
                leg = dict(zip(p.mech_pos, legs[j + 50]))
                X = np.stack([p.frame((s, s), None if a is None else math.radians(a), leg_hz=leg) for a, s in COND], 1)
                r = net.step(X)
                if j >= 20: acc = acc + r / 40
            np.save(f, acc.astype(np.float32)); print(b, d, round(time.time() - t), "s", flush=True)
