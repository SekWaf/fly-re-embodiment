"""Interleave short CPU surrogate updates and *real* full-map GPU forward steps.
No synapse editing, stimulus-to-action code or extra current in evaluation.
"""

from runtime import HERE, build, exclusive, omit_cpu_gap, torch

# isort: split
import argparse
import json
import time

import numpy as np
from focus import training
from rapid import Workspace


class Refresh:
    def __init__(self, f):
        self.f = f
        self.m, self.p = exclusive(build)("cuda", 15.0, compact=True)
        self.index = torch.as_tensor(self.p.inputs, device="cuda")
        self.kc = torch.as_tensor(
            np.flatnonzero(np.char.startswith(self.p.typ, "KC")), device="cuda"
        )
        self.x = torch.as_tensor(
            np.stack(list(training(self.p, f.wide, f.perturb).values()), 1), device="cuda"
        )
        self.zero = torch.zeros(self.m.n, self.x.shape[1], device="cuda")
        self.v = None
        self.done = None

    @exclusive
    @torch.no_grad()
    def compute(self, n):
        if self.done is not None:
            omit_cpu_gap(self.done)
        m, f = self.m, self.f
        m.load_state_dict(f.snapshot())
        R, _, self.v = m(
            self.zero,
            n,
            clamp=(self.index, self.x),
            voltage=self.v,
            return_voltage=True,
            avg_last=min(10, n),
        )
        torch.testing.assert_close(R[self.index], self.x, atol=1e-5, rtol=2e-5)
        assert torch.isfinite(self.v).all()
        # Compute boundary in one sparse multiply; no differentiating through external brain.
        out = R * m.log_out.exp()[m.type_index, None]
        ids = torch.as_tensor(f.paths, device="cuda")
        out[ids] = 0
        f.bound = m.spmm(out)[ids].cpu()
        f.init = R[ids].cpu()
        sat = float((R[:, 0] > 190).sum())
        kc = float(R[self.kc, 0].mean())
        self.done = time.perf_counter()
        Y = (f.pool @ f.init).view(-1, 2, R.shape[1])
        parts, s = f.objective(Y, f.init)
        penalty = (max(kc - 0.5, 0.0) / 0.4) ** 2 + sat * 0.004 if f.args.guard else 0.0
        return sum(parts.values()).item() + penalty, {
            "kc": kc,
            "loss": {k: round(v.item(), 4) for k, v in parts.items()},
            "reads": {k: np.round(v.numpy(), 3).tolist() for k, v in s.items()},
            "sat": sat,
        }


def run(a):
    start = time.time()
    f = Workspace(a)
    engine = Refresh(f)
    opt = torch.optim.Adam([f.delta], lr=a.lr)
    log = []
    best = np.inf
    for step in range(a.rounds + 1):
        if a.guard and step % 15 == 0:
            engine.v = None
        raw, info = engine.compute(a.steps if engine.v is not None else 200)
        info.update(round=step, raw=raw, t=round(time.time() - start, 2))
        log.append(info)
        if raw < best:
            best = raw
            torch.save(f.snapshot(), HERE / (a.out + ".pt"))
            best_delta = f.delta.detach().clone()
        print(
            step,
            info["t"],
            round(raw, 3),
            info["sat"],
            "yaw",
            np.round(info["reads"]["yaw"][2:8], 1),
            "DN/speed/ext/neck/pump",
            *[
                np.round(np.mean(info["reads"][k][s]), 2)
                for k, s in [
                    ("speed", slice(2, 8)),
                    ("ext", slice(14, 16)),
                    ("neck", slice(14, 16)),
                    ("pump", slice(16, 18)),
                ]
            ],
            "best",
            round(best, 3),
            flush=True,
        )
        (HERE / (a.out + ".json")).write_text(json.dumps({"args": vars(a), "log": log}))
        if (HERE / "STOP").exists() or step == a.rounds:
            break
        if raw > max(12, 4 * best):
            with torch.no_grad():
                f.delta.copy_(best_delta)
            opt = torch.optim.Adam([f.delta], lr=opt.param_groups[0]["lr"] * 0.7)
            engine.v = None
            engine.compute(160)
        for i in range(a.inner):
            opt.zero_grad()
            y, r = f.relax()
            terms, _ = f.objective(y, r)
            loss = sum(terms.values())
            loss.backward()
            torch.nn.utils.clip_grad_norm_([f.delta], 3.0, error_if_nonfinite=True)
            opt.step()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--parent", default="30")
    ap.add_argument("--start", default="r2")
    ap.add_argument("--lr", type=float, default=0.009)
    ap.add_argument("--inner", type=int, default=12)
    ap.add_argument("--steps", type=int, default=36)
    ap.add_argument("--rounds", type=int, default=30)
    ap.add_argument("--relax", type=int, default=14)
    ap.add_argument("--prior", type=float, default=0.002)
    ap.add_argument("--guard", action="store_true")
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--turn-scale", type=float, default=1.0)
    ap.add_argument("--continue-fit", action="store_true")
    ap.add_argument("--perturb", action="store_true")
    a = ap.parse_args()
    a.ref = a.parent
    a.frame = 1
    run(a)
