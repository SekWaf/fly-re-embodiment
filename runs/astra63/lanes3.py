"""CPU-only lane isolation fixture. No navigation evaluation."""

from runtime import Ports, load_wiring

# isort: split
import copy
import json
import multiprocessing as mp

import numpy as np
from parallel3 import FlyGymBody, Lane, Pool, episode, fit_reflected_strides, jobs, worker


def main():
    p = Ports(load_wiring("left_orns+even"), 15.0)
    with FlyGymBody(render=False) as b:
        curves = fit_reflected_strides(b)
    configs = jobs(81101, [60, -60, 15, -15], 6, 20, 0, ["active"])
    reference = []
    full = []
    for k, job in enumerate(configs):
        seed, deg, arm, dist, n, _tilt = job
        with FlyGymBody(
            seed=seed,
            render=False,
            proboscis=True,
            head_aim=True,
            anatomical_hinge=True,
            reflected_stride_curves=curves,
        ) as b:
            q = copy.copy(p)
            q.reset()
            gen = episode(b, q, seed, deg, arm, distance=dist, windows=n)
            x = next(gen)
            rng = np.random.default_rng(710 + k)
            traj = []
            rows = []
            for j in range(n):
                r = rng.uniform(0, 12, len(p.typ)).astype("f")
                r[p.inputs] = x
                counts = p.audit(r, x)
                traj.append((x, r, counts))
                try:
                    x = gen.send((r, counts))
                except StopIteration as end:
                    assert j == n - 1
                    rows = end.value
            reference.append(rows)
            full.append(traj)
    # launch children only after serial run
    pool = object.__new__(Pool)
    pool.p = p
    pool.main = Lane(p, curves)
    pool.children = []
    ctx = mp.get_context("spawn")
    try:
        for _ in range(3):
            a, b = ctx.Pipe()
            child = ctx.Process(target=worker, args=(b, p, curves), daemon=True)
            child.start()
            b.close()
            pool.children.append((a, child))
        frames = pool.send("start", configs)
        for j in range(20):
            buf = []
            for i in range(4):
                x, r, c = full[i][j]
                np.testing.assert_array_equal(x, frames[i])
                buf.append((r[pool.main.idx], c))
            frames = pool.send("step", buf)
        print("exact matching rows", [a == b for a, b in zip(frames, reference, strict=True)])
        assert json.dumps(frames) == json.dumps(reference)
    finally:
        pool.close()


if __name__ == "__main__":
    main()
