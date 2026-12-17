"""Round-three development: held bilateral mode, mirrored leg pulses, and current dissection."""

from runtime import HERE, build, exclusive, omit_cpu_gap, torch

# isort: split
import json
import sys
import time

import numpy as np
from focus import graph, groups, leg_replay
from rapid import state

OUT = HERE / "dev3"
OUT.mkdir(exist_ok=True)


class Modes:
    def __init__(self):
        self.m, self.p = exclusive(build)("cuda", 15.0, compact=True)
        w, p = graph()
        self.w = w
        self.twin = torch.as_tensor(w.twin, dtype=torch.long, device="cuda")
        self.gp = groups(p)
        self.frames = leg_replay(p, "active-24209-left")[50:130]
        self.done = None
        self.idx = torch.as_tensor(p.inputs, device="cuda")
        self.sad = torch.as_tensor(np.flatnonzero(p.typ == "SAD008"), device="cuda")
        # fixed surrogate leg drive and side-reflected perturbations; restrict to paired clamped rows.
        full = np.zeros(w.W.shape[0], dtype=np.float32)
        full[p.mech] = self.frames.mean(0)
        paired = np.isin(w.twin[p.mech], p.mech)
        full[p.mech[~paired]] = 0
        self.leg = 0.5 * (full + full[w.twin])
        self.shift = 0.5 * (full - full[w.twin])
        print("leg norm", np.linalg.norm(self.shift), len(self.sad))
        self.mask = np.ones(len(p.typ), bool)
        self.mask[p.inputs] = False
        assert np.array_equal(self.mask[w.twin], self.mask)

    @exclusive
    @torch.no_grad()
    def run(self, name):
        if self.done:
            omit_cpu_gap(self.done)
        m, p, w = self.m, self.p, self.w
        s = state(name)
        m.load_state_dict(s)
        legs = dict(zip(p.mech_pos, self.leg[p.mech]))
        outname = name.split("/")[-1]
        # identical ±55/105 air vs static ACV. Duplicate with SAD008 clamped to baseline.
        angles = [None, 55, -55, 105, -105]
        X = np.stack(
            [
                p.frame((l, l), None if a is None else np.deg2rad(a), leg_hz=legs)
                for a in angles
                for l in (0, 0.135)
            ],
            1,
        )
        X = np.concatenate([X, X, X[:, :2], X[:, :2]], 1)
        xt = torch.tensor(X, device="cuda")
        tw = self.twin
        zero = torch.zeros((m.n, 24), device="cuda")
        v = zero.clone()
        d = torch.zeros((m.n, 2), device="cuda")
        idx = self.idx
        g = m.log_gain.exp()[m.type_index, None]
        b = m.bias[m.type_index, None]
        o = m.log_out.exp()[m.type_index, None]

        def anti(x):
            return 0.5 * (x - x[tw])

        def sym(x):
            return 0.5 * (x + x[tw])

        pulse = torch.tensor(self.shift[p.inputs, None], device="cuda")
        grid = []
        # Warm, then fixed wind/odor from the same initial state. Exact twin projection only on reference.
        _, _, cold = m(
            zero[:, :1],
            80,
            clamp=(idx, torch.tensor(p.frame()[:, None], device="cuda")),
            return_voltage=True,
        )
        v[:] = sym(cold)
        sad = self.sad
        cols = torch.as_tensor([0, 1] * 5, device="cuda")
        acc = 0
        log = torch.zeros(2, device="cuda")
        for i in range(240):
            if i == 80:
                v[:, 20:] = v[:, :2].repeat(1, 2)
            u = v.clamp(0, 200)
            u[idx] = xt
            if i == 80:
                u[idx, 20:22] += pulse
                u[idx, 22:] -= pulse
            u[sad, 10:20] = u[sad, :2][:, cols]
            q = d * ((v[:, :2] > 0) & (v[:, :2] < 200))
            q[idx] = pulse if i == 80 else 0
            z = g * m.spmm(o * torch.cat([u, q], 1))
            v = v + 0.25 * (-v + b + z[:, :24])
            v[:, :2] = sym(v[:, :2])
            d = anti(0.75 * d + 0.25 * z[:, 24:])
            d[idx] = 0
            if i >= 80:
                scale = d.abs().amax(0).clamp(min=1)
                d /= scale
                log += scale.log()
                if i in (80, 84, 92, 100, 120, 140, 160, 180, 200, 220, 239):
                    grid.append(
                        (
                            i,
                            torch.cat([v[:, 20:22].clamp(0, 200), v[:, 22:].clamp(0, 200), d], 1)
                            .cpu()
                            .numpy()
                            .astype(float),
                            log.cpu().numpy().copy(),
                        )
                    )
                acc = acc + u
        R = (acc / 160).cpu().numpy()
        self.done = time.perf_counter()
        np.testing.assert_allclose(R[p.inputs, :20], X[:, :20], rtol=6e-6, atol=1e-5)
        check = [p.audit(R[:, j], X[:, j], 0.8) for j in range(20)]

        def diff(r, k):
            return r[self.gp[k, "left"]].mean(0) - r[self.gp[k, "right"]].mean(0)

        def yaw(r):
            return 4 * diff(r, "DNa02") + diff(r, "DNa01")

        def top(a):
            mass = np.bincount(w.type_index, weights=a)
            return {w.types[i]: float(mass[i]) for i in np.argsort(-abs(mass))[:10]}

        def budget(k):
            post = self.gp[k, "left"]
            coeff = (
                (w.W[post].multiply(g[post].cpu().numpy())).sum(0).A1
                * o.cpu().numpy().ravel()
                / len(post)
            )
            return [top(coeff * (R[:, j] - R[w.twin, j])) for j in (2, 3, 6, 7)]

        dynamics = []
        for i, r, growth in grid:
            r[:, 4:] *= np.exp(growth.astype(float))
            dynamics.append(
                {
                    "i": i,
                    "yaw": yaw(r).tolist(),
                    "norm": np.linalg.norm(r[:, 4:], axis=0).tolist(),
                    "top": top(r[:, 5] ** 2),
                }
            )
        out = {
            "inputs": check,
            "yaw": yaw(R).tolist(),
            "a1": budget("DNa01"),
            "a2": budget("DNa02"),
            "transient": dynamics,
        }
        (OUT / (outname + ".reset.json")).write_text(json.dumps(out, allow_nan=False))
        print(
            name,
            "yaw reference and cut",
            yaw(R)[:20].round(1),
            "pulse yaw ± & tangent",
            yaw(grid[-1][1]).round(3),
            "top",
            list(dynamics[-1]["top"])[:4],
            flush=True,
        )


def limit(w, p, s, level=0.5):
    j = np.flatnonzero((p.typ == "DNge123") & (p.side == "left")).item()
    t = w.type_index[j]
    a = float(w.W[j, j] - w.W[j, w.twin[j]])
    old = a * float((s["log_gain"][t] + s["log_out"][t]).exp())
    if old > level:
        s["log_out"][t] += float(np.log(level / old))
    return old


if __name__ == "__main__":
    job = Modes()
    for name in sys.argv[1:]:
        job.run(name)
        s = state(name)
        print("direct", name, limit(job.w, job.p, s))
        torch.save(s, OUT / ("cap" + name + ".pt"))
        job.run("dev3/cap" + name)
