"""Development road trials, or explicit locked confirmation matrix. No gait shortcuts."""

from runtime import HERE, build, omit_cpu_gap

# isort: split
import argparse
import hashlib
import json
import time

import numpy as np
from rapid import state
from walk import ARM, FlyGymBody, Stream, fit_reflected_strides, trial


def stats(t):
    rows = t["rows"]
    a = lambda f: np.asarray([f(r) for r in rows])
    inputs = {k: float(a(lambda r, k=k: r["input"][k]).sum()) for k in rows[0]["input"]}
    first = inputs["orn_left"] + inputs["orn_right"]
    wind = sum(v for k, v in inputs.items() if k.startswith(("C_", "E_")))
    xy = a(lambda r: r["xy"])
    d = np.linalg.norm(xy - t["target"], axis=1)
    yaw = np.unwrap(a(lambda r: r["yaw"])) - t["initial"]["yaw_rad"]
    s = {
        "orn": first,
        "wind": wind,
        "legs": inputs["legs_left"] + inputs["legs_right"],
        "yaw": np.rad2deg(yaw[-1]),
        "request": a(lambda r: r["yaw_request"]).mean(),
        "closest": d.min(),
        "end": d[-1],
        "path": np.linalg.norm(np.diff(xy, axis=0), axis=1).sum(),
        "foot": a(lambda r: bool(r["feet"])).sum(),
        "mouth": a(lambda r: r["wet"]).sum(),
        "pump": a(lambda r: r["pump_integral"]).max(),
        "extension": a(lambda r: r["applied"]["extension"]).max(),
        "minheight": a(lambda r: r["mouth"][1]).min(),
        "minmouth": a(lambda r: r["mouth"][0]).min(),
        "meal": a(lambda r: r["meal"]).sum(),
        "upright": a(lambda r: r["upright"]).min(),
    }
    return {k: round(float(v), 3) for k, v in s.items()}


class WalkingStream(Stream):
    last = None

    def step(self, frame, windows=1):
        if self.last is not None:
            omit_cpu_gap(self.last)
        r = super().step(frame, windows)
        self.last = time.perf_counter()
        return r


def road(args):
    start = time.time()
    m, p = build("cuda", 15.0)
    brain = WalkingStream(m, p)
    with FlyGymBody(render=False) as b:
        curves = fit_reflected_strides(b)
    for name in args.name:
        weights = state(name)
        m.load_state_dict(weights)
        sha = hashlib.sha256(
            b"".join(weights[x].numpy().tobytes() for x in sorted(weights))
        ).hexdigest()
        for seed in args.seeds:
            for deg in args.deg:
                for arm in args.arms:
                    if (HERE / "STOP").exists():
                        return
                    path = HERE / "road" / f"{name}-{seed}-{args.dist}-{deg}-{args.n}-{arm}.json"
                    if path.exists():
                        t = json.loads(path.read_text())
                        assert t["sha"] == sha
                    else:
                        with FlyGymBody(
                            seed=seed,
                            render=False,
                            proboscis=True,
                            head_aim=True,
                            anatomical_hinge=True,
                            reflected_stride_curves=curves,
                        ) as b:
                            t = trial(b, brain, seed, deg, arm, distance=args.dist, windows=args.n)
                        t.update(model=name, sha=sha)
                        path.parent.mkdir(exist_ok=True)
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
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--arms", nargs="+", choices=ARM, default=["active"])
    road(ap.parse_args())
