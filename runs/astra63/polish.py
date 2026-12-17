"""Calibrate motor responses against fresh trajectories, not rolling states from changing weights."""

from runtime import HERE, build, exclusive, omit_cpu_gap, torch

# isort: split
import argparse
import json
import time

import numpy as np
from focus import graph, leg_replay
from modes import limit
from rapid import make_readouts, state, summarize


class Polish:
    def __init__(self, contrast=False, no_speed=False):
        self.contrast = contrast
        self.no_speed = no_speed
        self.m, p = exclusive(build)("cuda", 15.0, compact=True)
        self.done = None
        w, _ = graph()
        self.p = p
        self.w = w
        ix = np.load(HERE / "selected.npy")
        self.ix = ix
        self.pool, self.counts = make_readouts(p, ix)
        protected = (
            w.table["class"].fillna("").isin(["ALLN", "ALPN", "Kenyon_Cell"]).to_numpy()
            | np.char.startswith(p.typ, "LH")
            | np.char.startswith(p.typ, "MBON")
        )
        types = np.setdiff1d(np.unique(w.type_index[ix]), np.unique(w.type_index[protected]))
        self.types = types
        self.ti = torch.as_tensor(w.type_index[ix])
        self.names = np.array([w.types[k] for k in types])
        self.t = torch.as_tensor(types)
        sub = w.W[ix][:, ix].tocsr()
        A = torch.sparse_csr_tensor(sub.indptr, sub.indices, sub.data, size=sub.shape)
        AT = A.transpose(0, 1).to_sparse_csr()

        class Mul(torch.autograd.Function):
            @staticmethod
            def forward(ctx, x):
                return A @ x

            @staticmethod
            def backward(ctx, g):
                return AT @ g.contiguous()

        self.mul = Mul.apply
        self.keys = ["log_gain", "log_out", "bias"]
        self.scale = torch.tensor([[1.0], [1.0], [10.0]])
        self.levels = (0, 0.16, 0.36)
        self.angles = (20, 40, 50, 60, 75, 100, 120, 140)
        self.goals = (
            torch.tensor(
                np.interp(self.angles, [20, 40, 60, 75, 120, 140], [14, 27, 36, 36, 24, 18]),
                dtype=torch.float32,
            )
            * 2.3333333
        )
        frames = leg_replay(p)
        legs = dict(zip(p.mech_pos, frames[50:].mean(0)))
        inputs = [
            p.frame((l, l), np.deg2rad(a), leg_hz=legs) for a in self.angles for l in self.levels
        ]
        inputs.extend([p.frame(), p.frame(fictive="left"), p.frame((0.16, 0.16), leg_hz=legs)])
        for foot, oral in [(("lf",), False), ((), True), (("lf", "rf"), True)]:
            inputs.append(p.frame((0.16, 0.16), feet=foot, mouth=oral, leg_hz=legs))
        self.X = torch.as_tensor(np.stack(inputs, 1), device="cuda")
        self.rows = torch.as_tensor(ix, device="cuda")
        self.idx = torch.as_tensor(p.inputs, device="cuda")
        self.dn = int(w.type_index[np.flatnonzero(p.typ == "DNge123")[0]])

    @exclusive
    @torch.no_grad()
    def refresh(self, s):
        if self.done:
            omit_cpu_gap(self.done)
        m = self.m
        m.load_state_dict(s)
        idx = self.idx
        X = self.X
        rows = self.rows
        g = m.log_gain.exp()[m.type_index, None]
        b = m.bias[m.type_index, None]
        o = m.log_out.exp()[m.type_index, None]
        zero = torch.zeros(m.n, 1, device="cuda")
        _, _, v = m(
            zero,
            80,
            clamp=(idx, torch.tensor(self.p.frame()[:, None], device="cuda")),
            return_voltage=True,
        )
        # Save low-pass voltages, not clipped group averages. 20 ms midpoint snapshots
        traj = [v[rows].expand(-1, X.shape[1])]
        total = 0
        for j in range(200):
            r = v.clamp(0, 200).expand(-1, X.shape[1]).contiguous()
            r[idx] = X
            v = v + 0.25 * (-v + b + g * m.spmm(o * r))
            if j % 4 == 3:
                traj.append(v[rows])
            if j >= 80:
                total = total + v[rows].clamp(0, 200)
        torch.testing.assert_close(r[idx], X)
        self.v = torch.stack(traj).cpu()
        self.y = total.cpu() / 120
        self.done = time.perf_counter()
        self.ref = self.current().detach()
        self.r = self.v.clamp(0, 200)
        # Mean total incoming current per recorded bin by inverting the Euler recurrence.
        self.rho = 0.75**4
        self.beta = 1 - self.rho
        _gain, output, bias = self.ref[:, self.ti, None].unbind()
        self.drive = (self.v[1:] - self.rho * self.v[:-1]) / self.beta - bias
        self.oldout = output.exp() * self.r[:-1]

    def current(self):
        return self.base.index_add(1, self.t, self.scale * self.change)

    def snapshot(self):
        return self.original | dict(zip(self.keys, self.current().detach().clone()))

    def approximate(self):
        # At zero displacement exact by construction. Approximate the change
        # of recurrent current from a 20ms sample, propagating *changes* only.
        a, o, b = self.current()[:, self.ti, None].unbind()
        aa, _, bb = self.ref[:, self.ti, None].unbind()
        gain = a.exp()
        out = o.exp()
        drive = (a - aa).expm1() * self.drive + (b - bb)
        dv = torch.zeros_like(self.v[0])
        res = 0
        for t in range(len(drive)):
            before = self.v[t] + dv
            rr = before.clamp(0, 200) + 0.015 * (before - before.detach())
            dv = self.rho * dv + self.beta * (drive[t] + gain * self.mul(out * rr - self.oldout[t]))
            if t >= 20:
                res = res + (self.v[t + 1] + dv).clamp(0, 200) - self.r[t + 1]
        return self.y + res / 30

    def objective(self, r):
        Y = (self.pool @ r).view(-1, 2, r.shape[1])
        x = summarize(Y, self.counts)
        yaw = x["yaw"][:24].reshape(-1, 3)
        clean = yaw[:, 0]
        on = yaw[:, 1:]
        no = x["yaw"][26]

        def sq(z):
            return z.square().mean()

        def over(z):
            return sq(z.relu())

        terms = {
            "air": sq(clean / 5),
            "odor": sq((on - self.goals[:, None]) / 17),
            "none": sq(no / 3),
            "fictive": sq(
                (Y[:2, :, 25] - Y[:2, :, 24] - torch.tensor([[14.0, 3.0], [5.0, -5.0]])) / 4.0
            ),
            "rest": sq((Y[0, :, 24] - 19) / 4),
            "walk": sq((x["speed"][:24] - 6.8) / 2),
            "pump": over((19 - x["pump"][28:]) / 5) + over((x["pump"][:28] - 6) / 4),
            "prior": 0.03 * self.change.square().sum(),
        }
        if self.no_speed:
            del terms["walk"]
        if self.contrast:
            # Same measured curve as in the first pass. Jointly fit the difference
            # between clean and odor, rather than accept a flat response via averaging.
            terms["difference"] = sq((on - clean[:, None] - self.goals[:, None]) / 10.0)
            terms["air"] = sq(clean / 4.0)
            terms["odor"] = sq((on - self.goals[:, None]) / 12.0)
            terms["fictive"] *= 2
            terms["prior"] *= 2
        return sum(terms.values()), {
            "yaw": yaw.detach().numpy().round(2).tolist(),
            "loss": {k: round(float(v.detach()), 4) for k, v in terms.items()},
        }

    def fit(self, parent, out, rounds, lr, inner):
        self.original = state(parent)
        direct = limit(self.w, self.p, self.original)
        self.base = torch.stack([self.original[k] for k in self.keys])
        self.change = torch.nn.Parameter(torch.zeros(3, len(self.t)))
        best = 1e20
        history = []
        start = time.time()
        print("parent", parent, "direct", direct, flush=True)
        for j in range(rounds + 1):
            s = self.snapshot()
            self.refresh(s)
            loss, data = self.objective(self.y)
            raw = float(loss.detach())
            history.append(data)
            if raw < best:
                best = raw
                saved = self.change.detach().clone()
                torch.save(s, HERE / (out + ".pt"))
            print(
                out,
                j,
                round(time.time() - start, 1),
                round(raw, 3),
                round(best, 3),
                "yaw",
                np.round(np.array(data["yaw"])[[2, 3, 5, 6]], 1).ravel(),
                flush=True,
            )
            (HERE / (out + ".polish.json")).write_text(
                json.dumps({"parent": parent, "direct": direct, "history": history})
            )
            if (HERE / "STOP").exists():
                raise SystemExit("stop")
            if j == rounds:
                break
            if raw > best * 1.7 + 2:
                lr *= 0.6
                with torch.no_grad():
                    self.change.copy_(saved)
                self.refresh(self.snapshot())
            opt = torch.optim.Adam([self.change], lr=lr / (1 + 0.12 * j))
            for k in range(inner):
                opt.zero_grad()
                obj, _ = self.objective(self.approximate())
                obj.backward()
                torch.nn.utils.clip_grad_norm_([self.change], 5.0, error_if_nonfinite=True)
                opt.step()
                with torch.no_grad():
                    self.change[:2, self.names == "DNge123"] = 0
        return best


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("parents", nargs="+")
    ap.add_argument("--rounds", default=12, type=int)
    ap.add_argument("--inner", default=9, type=int)
    ap.add_argument("--lr", default=0.005, type=float)
    ap.add_argument("--contrast", action="store_true")
    ap.add_argument("--no-speed", action="store_true")
    a = ap.parse_args()
    p = Polish(a.contrast, a.no_speed)
    for parent in a.parents:
        p.fit(parent, a.tag + parent[-2:], a.rounds, a.lr, a.inner)
