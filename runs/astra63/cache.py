"""Full graph reference fields; used only for optimizing, never for inference."""

from runtime import HERE, build, checkpoint, exclusive, torch

# isort: split
import sys
import time

import numpy as np
from focus import training


@torch.no_grad()
def fields(model, p, trials, steps=(80, 100)):
    dev = model.bias.device
    X = torch.tensor(np.stack(list(trials.values()), 1), device=dev)
    idx = torch.as_tensor(p.inputs, device=dev)
    v = None
    results = []
    for steps_now in steps:
        r, _, v = model(
            torch.zeros(model.n, len(trials), device=dev),
            steps_now,
            clamp=(idx, X),
            voltage=v,
            return_voltage=True,
            avg_last=12,
        )
        R = r.cpu().numpy()
        for j, x in enumerate(trials.values()):
            p.audit(R[:, j], x)
        results.append(R)
        print("sat", round((R >= 199).mean(), 5), "rest", round(R[:, 0].mean(), 3), flush=True)
    return results


if __name__ == "__main__":
    start = time.time()
    m, p = exclusive(build)("cuda", 15.0, compact=True)
    name = sys.argv[1]
    path = checkpoint("v4", int(name)) if name.isdigit() else HERE / (name + ".pt")
    m.load_state_dict(torch.load(path, map_location="cuda", weights_only=True))
    trials = training(p, wide="wide" in sys.argv)
    R = exclusive(fields)(m, p, trials)
    np.save(HERE / (name + ".fields.npy"), np.stack(R))
    print("elapsed", time.time() - start)
