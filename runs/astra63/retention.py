"""Replay only v4 TRAINING stimuli with its own recording losses. No held trials."""

from runtime import HERE, ROOT, build, exclusive, torch

# isort: split
import hashlib
import json
import sys
import time

import numpy as np
from rapid import state


def library(m, p):
    # The original training driver isn't importable. Pin its exact training-only
    # definitions instead of copying targets (or invoking any optimisation).
    src = (ROOT / "runs/rate-fit/fit4.py").read_bytes()
    digest = hashlib.sha256(src.replace(b"\r\n", b"\n")).hexdigest()
    if digest != "8b79736449dfeddaf94f02565c44b2a0b7341717e9c2aa93b5fc70e5c9034d40":
        raise ValueError(("Re-audit fit4 before reusing definitions", digest))
    lines = src.decode().splitlines()
    from types import SimpleNamespace

    import pandas as pd

    w = SimpleNamespace(
        table=pd.read_pickle("runs/new-approach/table_left_orns_even.pkl"),
        twin=np.load("runs/new-approach/twin_left_orns_even.npy"),
    )
    env = {
        "typ": p.typ,
        "side": p.side,
        "w": w,
        "dev": str(m.bias.device),
        "m": m,
        "np": np,
        "torch": torch,
        "json": json,
        "W_OLSEN": 3.0,
        "klass": w.table["class"].fillna("").astype(str).to_numpy(),
    }
    exec("\n".join(lines[35:117] + lines[147:193]), env)  # noqa: S102 - pinned local training code
    return env


@exclusive
@torch.no_grad()
def replay(names):
    start = time.time()
    m, p = build("cuda", 15.0, compact=True)
    e = library(m, p)
    X = e["clamp_fit"]
    idx = e["clamp_idx"]
    for name in names:
        weights = state(name)
        sha = hashlib.sha256(
            b"".join(weights[k].numpy().tobytes() for k in sorted(weights))
        ).hexdigest()
        m.load_state_dict(weights)
        rs = []
        for x in X.split(16, 1):
            r, _ = m(torch.zeros(m.n, x.shape[1], device=x.device), 80, clamp=(idx, x), avg_last=20)
            torch.testing.assert_close(r[idx], x, rtol=2e-5, atol=1e-5)
            assert torch.isfinite(r).all()
            rs.append(r)
        r = torch.cat(rs, 1)
        losses = {k: float(v) for k, v in e["losses"](r).items()}
        report = {
            "sha": sha,
            "losses": losses,
            "names": [k for k, _ in e["conds"]],
            "inputs": {s: X[p.side[p.orn] == s].sum(0).tolist() for s in ["left", "right"]},
        }
        for group in ("LHI", "MBI", "PNI", "DNI", "ln_idx"):
            report[group] = {str(k): r[ix].mean(0).tolist() for k, ix in e[group].items()}
        (HERE / (name + ".retain.json")).write_text(json.dumps(report))
        print(
            name,
            round(time.time() - start, 1),
            {k: round(v, 4) for k, v in losses.items()},
            flush=True,
        )


if __name__ == "__main__":
    replay(sys.argv[1:])
