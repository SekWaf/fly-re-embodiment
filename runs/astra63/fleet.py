"""Lockstep independent MuJoCo instances. One full map times a dense matrix of receptor columns."""

from runtime import HERE, build, exclusive, omit_cpu_gap, torch

# isort: split
import argparse
import copy
import hashlib
import json
import time
from contextlib import ExitStack

import numpy as np
from rapid import state
from road import stats
from walk import ARM, FlyGymBody, episode, fit_reflected_strides


class Batch:
    def __init__(self, m, p, n):
        self.m = m
        self.p = p
        self.v = None
        self.idx = torch.as_tensor(p.inputs, device="cuda")
        self.zero = torch.zeros(m.n, n, device="cuda")
        self.last = None

    @exclusive
    @torch.no_grad()
    def step(self, frames, n=4):
        if self.last is not None:
            omit_cpu_gap(self.last)
        X = torch.as_tensor(np.stack(frames, 1), device="cuda")
        r, _, self.v = self.m(
            self.zero, n, clamp=(self.idx, X), avg_last=n, voltage=self.v, return_voltage=True
        )
        R = r.cpu().numpy()
        self.last = time.perf_counter()
        return [(R[:, i], self.p.audit(R[:, i], x, 0.005 * n)) for i, x in enumerate(frames)]


def batch(m, p, curves, jobs):
    batch = Batch(m, p, len(jobs))
    traj = []
    with ExitStack() as stack:
        for seed, deg, arm, dist, n in jobs:
            b = stack.enter_context(
                FlyGymBody(
                    seed=seed,
                    render=False,
                    proboscis=True,
                    head_aim=True,
                    anatomical_hinge=True,
                    reflected_stride_curves=curves,
                )
            )
            port = copy.copy(p)
            port.reset()
            traj.append(episode(b, port, seed, deg, arm, distance=dist, windows=n))
        batch.step([p.frame()] * len(jobs), 80)
        frames = [next(t) for t in traj]
        start = time.time()
        for i in range(jobs[0][-1]):
            if i % 50 == 0:
                print("window", i, "elapsed", round(time.time() - start, 1), flush=True)
            if (HERE / "STOP").exists():
                raise SystemExit("Stopped")
            feedback = batch.step(frames)
            frames = []
            finished = []
            for t, r in zip(traj, feedback):
                try:
                    frames.append(t.send(r))
                except StopIteration as done:
                    finished.append(done.value)
            if finished:
                assert len(finished) == len(jobs)
                return finished
    raise ValueError("Missing final window")


def run(args):
    start = time.time()
    m, p = exclusive(build)("cuda", 15.0, compact=True)
    with FlyGymBody(render=False) as b:
        curves = fit_reflected_strides(b)
    for name in args.name:
        weights = state(name)
        m.load_state_dict(weights)
        sha = hashlib.sha256(
            b"".join(weights[k].numpy().tobytes() for k in sorted(weights))
        ).hexdigest()
        root = HERE / "fleet"
        root.mkdir(exist_ok=True)
        for seed in args.seeds:
            jobs = [(seed, d, arm, args.dist, args.n) for d in args.deg for arm in args.arms]
            for start_idx in range(0, len(jobs), args.batch):
                col = jobs[start_idx : start_idx + args.batch]
                paths = [
                    root / f"{name}-{s}-{dist}-{deg}-{n}-{a}.json" for s, deg, a, dist, n in col
                ]
                if all(path.exists() for path in paths):
                    for path in paths:
                        assert json.loads(path.read_text())["sha"] == sha
                    continue
                for path, t in zip(paths, batch(m, p, curves, col), strict=True):
                    t.update(model=name, sha=sha)
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(json.dumps(t, allow_nan=False))
                    tmp.replace(path)
                    print(round(time.time() - start, 1), path.stem, stats(t), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="+")
    ap.add_argument("--deg", type=int, nargs="+", default=[60, -60, 15, 165])
    ap.add_argument("--dist", type=int, default=6)
    ap.add_argument("--seeds", nargs="+", type=int, default=[81101])
    ap.add_argument("--n", type=int, default=110)
    ap.add_argument("--arms", nargs="+", choices=ARM, default=["active"])
    ap.add_argument("--batch", type=int, default=4)
    run(ap.parse_args())
