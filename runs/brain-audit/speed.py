import sys, time; sys.path.insert(0, "runs/astra63")
import runtime as rt, torch, numpy as np
torch.set_num_threads(6)
m, p = rt.build("cpu", 15.0, compact=True)
print("n", m.n, "inputs", len(p.inputs))
for b in (4, 16):
    x = torch.as_tensor(np.tile(p.frame()[:, None], (1, b)))
    t = time.time(); m(torch.zeros(m.n, b), 10, clamp=(torch.as_tensor(p.inputs), x)); print(b, (time.time() - t) / 10, "s/step")
