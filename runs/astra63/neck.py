"""Offline motor calibration: fit gain/bias of CvN7 and shared output scales of real immediate inputs.

Constrained to known signs and types. No new connections or online drive; full replay essential
because changing a type changes all its outputs, not just one contact with the neck motor.
"""

from runtime import HERE, torch

# isort: split
import sys

import numpy as np
from rapid import graph, state


def calibrate(name, out, weight=1.0):
    w, p = graph()
    s = state(name)
    R = np.load(HERE / f"{name}.fields.npy", mmap_mode="r")
    ix = np.flatnonzero(p.typ == "CvN7")
    assert len(ix) == 2
    k = w.type_index[ix[0]]
    inc = w.W[ix].tocoo()
    pre = inc.col
    types, slots = np.unique(w.type_index[pre], return_inverse=True)
    O = np.exp(s["log_out"].numpy()[w.type_index[pre]])
    # Pooled motor target. Positive and inhibitory currents are not sign-flipped.
    contrib = np.zeros((len(types), 2, 2, R.shape[2]), np.float32)
    np.add.at(
        contrib, (slots, inc.row), (inc.data * O)[:, None, None] * R[:, pre].transpose(1, 0, 2)
    )
    wet = [14, 15, 16, 17, 18, 19, 20, 21, 40, 41, 42, 43, 44, 45, 46, 47]
    dry = np.setdiff1d(np.arange(R.shape[2]), wet)
    delta = contrib[:, :, :, wet].mean((1, 2, 3)) - contrib[:, :, :, dry].mean((1, 2, 3))
    print(
        "neck incoming",
        len(types),
        "differential",
        [(w.types[types[i]], float(delta[i])) for i in np.argsort(-abs(delta))[:12]],
    )
    print("gain", s["log_gain"][k], "bias", s["bias"][k])
    C = torch.from_numpy(contrib)
    best = np.inf
    # multistart log gain search, same coefficients for all stimulus columns
    for g0 in [0.0, 2.0, 4.0, 6.0]:
        z = torch.zeros(len(types), requires_grad=True)
        g = torch.tensor(g0, requires_grad=True)
        b = torch.tensor(0.0, requires_grad=True)
        opt = torch.optim.Adam([z, g, b], lr=0.045)
        for i in range(320):
            opt.zero_grad()
            v = (C * (z + g).exp()[:, None, None, None]).sum(0) + 10 * b
            # constrain both sides, first and later windows, while not requiring
            # a specific value below threshold in the dry state
            wet_loss = (
                torch.relu(20 - v[:, :, wet]).square().mean()
                + torch.relu(v[:, :, wet] - 32).square().mean()
            )
            dry_loss = torch.relu(v[:, :, dry] - 2.0).square().mean()
            prior = (
                0.05 * (z.square().sum() + g.square() + b.square())
                + 0.5 * torch.relu(z.abs() - 1.5).square().sum()
            )
            loss = wet_loss + dry_loss + weight * prior
            if float(loss.detach()) < best:
                best = float(loss.detach())
                saved = [x.detach().clone() for x in (z, g, b, v)]
            loss.backward()
            opt.step()
    z, g, b, v = saved
    print(
        "adjustments", [(w.types[types[i]], round(float(z[i]), 3)) for i in z.abs().topk(8).indices]
    )
    print(
        "best",
        best,
        "log_gain",
        float(g),
        "bias",
        float(10 * b),
        "late",
        v[:, 1].clamp(0, 200).sum(0).numpy().round(1),
    )
    s["log_gain"][k] = g
    s["bias"][k] = 10 * b
    s["log_out"][types] += z
    torch.save(s, HERE / f"{out}.pt")


if __name__ == "__main__":
    calibrate(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
