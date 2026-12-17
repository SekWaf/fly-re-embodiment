"""Experimental extension of v4 anti-saturation prior over longer horizons.
Project high-resting, non-olfactory types toward neutral type parameters.
No online suppression. This is a regularizer, not a measured firing ceiling.
"""

from runtime import HERE, build, torch

# isort: split
import json
import sys
import time

import numpy as np
from cache import fields
from focus import training
from rapid import state


@torch.no_grad()
def steady(m, p, s, tag):
    t = time.time()
    excluded = np.unique(m.type_index[p.inputs].cpu().numpy())
    idx = m.type_index.cpu().numpy()
    nt = np.bincount(idx)
    clean = p.frame()
    stim = torch.as_tensor(clean, device="cuda")[:, None].expand(-1, 4).contiguous()
    sensory = torch.as_tensor(p.inputs, device="cuda")
    zero = torch.zeros(m.n, 4, device="cuda")
    log = []
    for k in range(6):
        m.load_state_dict(s)
        r, _ = m(zero, 220, clamp=(sensory, stim), avg_last=20)
        rates = r[:, 0].cpu().numpy()
        p.audit(rates, clean)
        mean = np.bincount(idx, weights=rates) / nt
        hot = mean > 60
        hot[excluded] = False
        names = np.unique(p.typ[hot[idx]])
        print(k, round(time.time() - t, 1), int((rates > 190).sum()), hot.sum(), names[:12])
        log.append({"over190": int((rates > 190).sum()), "types": names.tolist()})
        if not hot.any() or k == 5:
            break
        for key in ["log_gain", "log_out", "bias"]:
            s[key][hot] *= 0.5
    torch.save(s, HERE / f"{tag}.pt")
    (HERE / f"{tag}.settle.json").write_text(json.dumps(log))
    np.save(HERE / f"{tag}.fields.npy", np.stack(fields(m, p, training(p))))


if __name__ == "__main__":
    m, p = build("cuda", 15.0)
    steady(m, p, state(sys.argv[1]), sys.argv[2])
