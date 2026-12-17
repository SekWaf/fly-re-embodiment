"""Dev dissection: same held replay; one bilateral cell type loses wind modulation per arm."""

from runtime import exclusive, omit_cpu_gap, torch

# isort: split
import json
import time

import numpy as np
from modes import OUT, Modes
from rapid import state

RELAY = ["SAD008", "AN03A008", "DNa03", "LAL024", "LAL011", "LAL035", "DNa11"]


@exclusive
@torch.no_grad()
def perturb(job, name, angle):
    m, p = job.m, job.p
    idx = job.idx
    legs = dict(zip(p.mech_pos, job.leg[p.mech]))
    trial = np.stack(
        [
            p.frame((q, q), None if a is None else np.deg2rad(a), leg_hz=legs)
            for a in [None, angle, -angle]
            for q in (0.0, 0.135)
        ],
        1,
    )
    xt = torch.as_tensor(np.column_stack([trial] + [trial[:, 2:]] * len(RELAY)), device="cuda")
    ablate = []
    template = []
    for j, key in enumerate(RELAY):
        nodes = np.flatnonzero(p.typ == key)
        assert len(nodes)
        for node in nodes:
            for i in range(4):
                ablate.append((node, 6 + 4 * j + i))
                template.append((node, i % 2))
    dest = tuple(torch.as_tensor(np.array(ablate).T, device="cuda"))
    src = tuple(torch.as_tensor(np.array(template).T, device="cuda"))
    if job.done:
        omit_cpu_gap(job.done)
    m.load_state_dict(state(name))
    g = m.log_gain.exp()[m.type_index, None]
    b = m.bias[m.type_index, None]
    o = m.log_out.exp()[m.type_index, None]
    _, _, v = m(
        torch.zeros(m.n, 1, device="cuda"),
        80,
        clamp=(idx, torch.as_tensor(p.frame()[:, None], device="cuda")),
        return_voltage=True,
    )
    acc = 0
    for step in range(240):
        v[:, :2] = 0.5 * (v[:, :2] + v[job.twin, :2]) if step else v[:, :1]
        r = v.clamp(0, 200).expand(-1, xt.shape[1]).contiguous()
        r[idx] = xt
        r[dest] = r[src]
        if step >= 80:
            acc = acc + r
        v = v + 0.25 * (-v + b + g * m.spmm(o * r))
    R = (acc / 160).cpu().numpy()
    job.done = time.perf_counter()
    np.testing.assert_allclose(R[p.inputs], xt.cpu().numpy(), rtol=7e-6, atol=1e-5)
    counts = [p.audit(R[:, i], trial[:, i], 0.8) for i in range(6)]

    def d(k):
        return R[job.gp[k, "left"]].mean(0) - R[job.gp[k, "right"]].mean(0)

    vals = (4 * d("DNa02") + d("DNa01"))[2:].reshape(-1, 4)
    out = {"inputs": counts, "yaw": dict(zip(["intact", *RELAY], vals.tolist()))}
    (OUT / f"{name}.{angle}.relay.json").write_text(json.dumps(out, allow_nan=False))
    print(name, angle, vals[:, :2].round(1).tolist(), flush=True)


if __name__ == "__main__":
    job = Modes()
    for d in range(31, 35):
        for a in [55, 105]:
            perturb(job, f"fast{d}", a)
