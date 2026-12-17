"""Headless process lanes. Four CPU lanes including the governor-paced GPU parent.

Each lane owns one MuJoCo instance. Only frames, logged/readout rate rows and
integrals cross pipes. No reduced model, controller skipping or dt changes.
"""

from runtime import HERE, build, exclusive

# isort: split
import argparse
import hashlib
import json
import multiprocessing as mp
import time
import traceback
from contextlib import ExitStack

import numpy as np
from fleet import Batch, FlyGymBody, fit_reflected_strides
from rapid import state
from road import stats
from score import require
from transfer import groups
from walk import ARM, episode

from fly_reembodiment.rate_loop import Effectors


def columns(p):
    eff = Effectors(p, json.loads((HERE / "calibration.json").read_text()))
    return np.unique(np.concatenate([eff.idx, *groups(p).values()]))


class Lane:
    def __init__(self, p, curves):
        self.p = p
        self.curves = curves
        self.idx = columns(p)
        self.full = np.full(len(p.typ), np.nan, np.float32)
        self.stack = ExitStack()

    def start(self, config):
        self.stack.close()
        seed, deg, arm, dist, n, tilt = config
        b = self.stack.enter_context(
            FlyGymBody(
                seed=seed,
                render=False,
                proboscis=True,
                head_aim=True,
                anatomical_hinge=True,
                reflected_stride_curves=self.curves,
            )
        )
        self.p.reset()
        self.it = episode(b, self.p, seed, deg, arm, distance=dist, windows=n, tilt=tilt)
        return next(self.it)

    def step(self, payload):
        r, counts = payload
        self.full[self.idx] = r
        try:
            return self.it.send((self.full, counts))
        except StopIteration as done:
            self.stack.close()
            return done.value


def worker(pipe, p, curves):
    lane = Lane(p, curves)
    try:
        while True:
            msg = pipe.recv()
            if msg is None:
                break
            op, data = msg
            pipe.send(getattr(lane, op)(data))
    except EOFError:
        pass
    except Exception:  # noqa: BLE001 - relay any child failure to its parent
        pipe.send(traceback.format_exc())
    finally:
        lane.stack.close()
        pipe.close()


class Pool:
    def __init__(self):
        self.m, self.p = exclusive(build)("cuda", 15.0, compact=True)
        with FlyGymBody(render=False) as b:
            curves = fit_reflected_strides(b)
        self.main = Lane(self.p, curves)
        self.children = []
        ctx = mp.get_context("spawn")
        for _ in range(3):
            local, remote = ctx.Pipe()
            child = ctx.Process(target=worker, args=(remote, self.p, curves), daemon=True)
            child.start()
            remote.close()
            self.children.append((local, child))

    def close(self):
        self.main.stack.close()
        for pipe, child in self.children:
            if child.is_alive():
                try:
                    pipe.send(None)
                except (EOFError, OSError):
                    pass
            pipe.close()
            child.join(8)
            if child.is_alive():
                child.terminate()
                child.join()

    def send(self, op, items):
        used = self.children[: len(items) - 1]
        for (pipe, _), data in zip(used, items[1:], strict=True):
            pipe.send((op, data))
        result = [getattr(self.main, op)(items[0])]
        for pipe, _ in used:
            if not pipe.poll(90):
                raise TimeoutError("body lane")
            v = pipe.recv()
            if isinstance(v, str):
                raise RuntimeError(v)  # noqa: TRY004 - child traceback, not a type mismatch
            result.append(v)
        return result

    def batch(self, configs):
        t = time.perf_counter()
        n = configs[0][4]
        net = Batch(self.m, self.p, len(configs))
        self.p.reset()
        net.step([self.p.frame()] * len(configs), 80)
        frames = self.send("start", configs)
        for i in range(n):
            if (HERE / "STOP").exists():
                raise SystemExit("Stopped")
            if i % 50 == 0:
                print(i, round(time.perf_counter() - t, 2), flush=True)
            result = net.step(frames)
            frames = self.send("step", [(r[self.main.idx], c) for r, c in result])
        require(all(len(r["rows"]) == n for r in frames), "incomplete")
        return frames

    def run(self, name, root, configs, compare=False):
        w = state(name)
        self.m.load_state_dict(w)
        sha = hashlib.sha256(b"".join(w[k].numpy().tobytes() for k in sorted(w))).hexdigest()
        root.mkdir(parents=True, exist_ok=True)
        for i in range(0, len(configs), 4):
            jobs = configs[i : i + 4]
            paths = [
                root / f"{name.split('/')[-1]}-{s}-{dist}-{deg}-{n}-{tilt}-{a}.json"
                for s, deg, a, dist, n, tilt in jobs
            ]
            if not compare and all(x.exists() for x in paths):
                for path in paths:
                    require(json.loads(path.read_text())["sha"] == sha, "changed model")
                continue
            print(name, jobs, flush=True)
            for path, job, t in zip(paths, jobs, self.batch(jobs), strict=True):
                s, deg, a, dist, n, tilt = job
                t.update(model=name, sha=sha, tilt=tilt)
                if compare:
                    old = json.loads(
                        (HERE / "fleet" / f"{name}-{s}-{dist}-{deg}-150-{a}.json").read_text()
                    )
                    require(sha == old["sha"], "old model")
                    new = json.loads(json.dumps(t["rows"]))
                    print("prefix equal", deg, old["rows"][:n] == new, flush=True)
                    if old["rows"][:n] != new:
                        for j, (x, y) in enumerate(zip(old["rows"], new)):
                            if x != y:
                                print(
                                    "first diff",
                                    j,
                                    [(k, x[k], y[k]) for k in x if x[k] != y[k]],
                                    flush=True,
                                )
                                break
                        print("final xy", old["rows"][n - 1]["xy"], new[-1]["xy"], flush=True)
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(t, allow_nan=False))
                tmp.replace(path)
                print(path.stem, stats(t), flush=True)


def jobs(seed, degrees, dist, n, tilt, arms=ARM):
    return [(seed, d, a, dist, n, tilt) for a in arms for d in degrees]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("seeds", type=int, nargs="*")
    ap.add_argument("--angles", nargs="+", type=int, default=[60, -60, 11, 171])
    ap.add_argument("--tilt", type=int, default=0)
    ap.add_argument("--dist", type=int, default=8)
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--arms", nargs="+", choices=ARM, default=ARM)
    args = ap.parse_args()
    root = HERE / "dev3" / args.tag / "walk"
    pool = Pool()
    try:
        if args.tag == "compare":
            pool.run("r10", root, jobs(81101, [60, -60, 15, -15], 6, 20, 0, ["active"]), True)
        else:
            assert json.loads((root.parent / "held.json").read_text())["walk_gate"]
            for d in args.seeds:
                assert d in (31, 32, 33, 34)
                pool.run(
                    "dev3/" + args.tag + str(d),
                    root,
                    jobs(88200 + d, args.angles, args.dist, args.n, args.tilt, args.arms),
                )
    finally:
        pool.close()
