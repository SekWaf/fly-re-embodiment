"""How fast does the brain step on the processor? usage: cpu_speed.py THREADS"""
import sys, time; T = int(sys.argv[1]); sys.argv = sys.argv[:1]
from common import *
m, p = build(T); m.load_state_dict(torch.load("runs/brain-audit/out/Q31.pt", map_location="cpu", weights_only=True))
for n in (14, 56):
    net = Batch(m, p, n); X = np.tile(p.frame()[:, None], (1, n)); net.step(X, 4); t = time.time(); net.step(X, 20); print(n, "conditions:", round((time.time() - t) / 20, 3), "s per 5 ms step with", T, "threads", flush=True)
