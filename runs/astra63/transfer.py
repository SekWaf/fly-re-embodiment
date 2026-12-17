"""Experimental calibration of *type parameters only*. No policy, reward or body.

N = physiological targets; B adds indirect walking targets; BF also adds
feeding inequalities. B/BF require separate permission; see REPORT.md.
"""

import argparse
import json
import math
import time

from runtime import build, checkpoint, restore, torch

# isort: split
import numpy as np

from fly_reembodiment.motor import DNA01_GAIN, DNA02_GAIN
from fly_reembodiment.rate_loop import SIDES

# DNa02 and DNa01 order matters for the yaw operator.
GROUPS = (
    "DNa02",
    "DNa01",
    "LAL138",
    "ER1",
    "ER3a",
    "PFNa",
    "CL249",
    "DNg97",
    "DNg100",
    "MN9",
    "MN4a",
    "MN6",
    "CvN7",
    "MN11D",
    "MN11V",
    "EPG",
    "FC2",
    "PFL3",
)


def groups(p):
    indices = {}
    for g in GROUPS:
        match = p.typ == g
        if g in ("ER1", "ER3a"):
            match |= np.char.startswith(p.typ, g + "_")
        if g == "FC2":
            match = np.isin(p.typ, ["FC2A", "FC2B", "FC2C"])
        for side in SIDES:
            idx = np.flatnonzero(match & (p.side == side))
            if not len(idx):
                raise ValueError((g, side))
            indices[g, side] = idx
    return indices


def conditions(p):
    # Only one orientation needed for fitting the evened map. No leg asymmetry
    # shortcut in the independent checks. No vinegar side comparison here.
    trials = {"rest": p.frame(), "fictive": p.frame(fictive="left")}
    for deg in (60, 120):
        for fraction in (0.0, 0.16, 0.36):
            trials[deg, fraction] = p.frame((fraction,) * 2, math.radians(deg))
    for fraction in (0.0, 0.16):
        for key, feet, mouth in [
            ("tarsus", ("lf",), False),
            ("both", ("lf", "rf"), False),
            ("oral", (), True),
            ("eating", ("lf", "rf"), True),
        ]:
            trials[key, fraction] = p.frame((fraction,) * 2, feet=feet, mouth=mouth)
    return trials


def objective(R, trials, variant, counts):
    """R[condition, group, side] in Hz. Constraints, not additional currents."""
    a = {k: dict(zip(GROUPS, r)) for k, r in zip(trials, R)}
    rest = a["rest"]

    def pool(x, *gs):
        return sum((counts[g] * x[g]).sum() for g in gs)

    def speed(x):
        # Frozen spiking-speed anchor transferred to rates. Penalise a request
        # beyond the body ceiling only via the linear, pre-clip request.
        return 7.0 / 6.296875 * pool(x, "DNg97", "DNg100") / 4

    def yaw(x):
        z = DNA02_GAIN * x["DNa02"] + DNA01_GAIN * x["DNa01"]
        return z[0] - z[1]

    def sq(values):
        return torch.stack(values).square().mean()

    loss = {}
    loss["rest"] = sq(
        [
            (rest[k].mean() - mean) / sd
            for k, mean, sd in [
                ("DNa02", 19, 5),
                ("CL249", 6, 2),
                ("LAL138", 31, 12.6),
                ("ER1", 4.5, 1.7),
                ("ER3a", 5.2, 2.7),
            ]
        ]
    )
    loss["fictive"] = sq(
        [
            (a["fictive"][g][s] - rest[g][s] - v) / 3
            for g, ip, co in [("DNa02", 14.0, 3.0), ("DNa01", 5.0, -5.0)]
            for s, v in enumerate((ip, co))
        ]
    )
    # Soft ordering constraints, no measured amplitude at our wind speed.
    tuning, turn, walk = [], [], [(speed(rest) - 6) / 1.5]
    # Fig 5D pooled by eye across both sides, ON only; black is AFTER,
    # not before. Clean-air yaw gets a weak shrinkage to zero, NOT black.
    for deg, target in ((60, 36.0), (120, 24.0)):
        clean = a[deg, 0.0]
        for g in ("ER1", "ER3a"):
            tuning.extend(
                [
                    torch.relu(1.0 + clean[g][0] - rest[g][0]),
                    torch.relu(1.0 + rest[g][1] - clean[g][1]),
                ]
            )
        turn.append(yaw(clean) / 10.0)
        walk.append((speed(clean) - 6) / 1.5)
        for fraction in (0.16, 0.36):
            x = a[deg, fraction]
            turn.append((yaw(x) - target) / 8.0)
            # Fig 5E ~8; the actuator calibration only extends to 7.115 mm/s.
            walk.extend([(speed(x) - 7.115291874266165) / 1.5, (x["CL249"].mean() - 11.8) / 3])
    pref = a[60, 0.0]["PFNa"][0]
    tuning.extend(torch.relu(1.0 + v - pref) for v in (a[60, 0.0]["PFNa"][1], *a[120, 0.0]["PFNa"]))
    loss["tuning"] = sq(tuning)
    if variant in ("B", "BF"):
        loss["turn"] = sq(turn)
        loss["walk"] = sq(walk)
    if variant == "BF":
        extend, feed, halt = [], [], []
        for key, x in a.items():
            tasting = key[0] in ("oral", "eating", "tarsus", "both")
            wet = key[0] in ("oral", "eating")
            extension = pool(x, "MN9", "MN4a", "MN6")
            neck = pool(x, "CvN7")
            pump = pool(x, "MN11D", "MN11V")
            for cmd in (extension, neck):
                extend.append(torch.relu(40.0 - cmd) / 10 if tasting else torch.relu(cmd - 4.0) / 5)
            feed.append(torch.relu(22.0 - pump) / 5 if wet else torch.relu(pump - 4.0) / 4)
            if tasting:
                halt.append(torch.relu(speed(x) - 0.5))
        loss.update(extend=sq(extend), feed=sq(feed), halt=sq(halt))
    return loss


class Fit:
    """Backpropagate only a small readout Jacobian at a time, as in fit4."""

    def __init__(self, m, p, variant, steps=80):
        self.m, self.p, self.variant, self.steps = m, p, variant, steps
        self.trials = conditions(p)
        dev = m.bias.device
        self.idx = torch.as_tensor(p.inputs, device=dev)
        self.X = torch.as_tensor(np.stack(list(self.trials.values()), 1), device=dev)
        ids = groups(p)
        self.counts = {k: torch.tensor([len(ids[k, s]) for s in SIDES], device=dev) for k in GROUPS}
        self.cells = torch.as_tensor(np.concatenate(list(ids.values())), device=dev)
        self.sizes = [len(v) for v in ids.values()]
        self.params = [m.log_gain, m.log_out, m.bias]
        self.base = [x.detach().clone() for x in self.params]
        self.optimizer = torch.optim.Adam(
            [{"params": self.params[:2], "lr": 0.024}, {"params": [m.bias], "lr": 0.24}]
        )

    def piece(self, x):
        r, _ = self.m(
            torch.zeros(self.m.n, x.shape[1], device=x.device),
            self.steps,
            clamp=(self.idx, x),
            avg_last=min(20, self.steps),
            leak_grad=0.1,
        )
        if not torch.is_grad_enabled() and (
            not torch.allclose(r[self.idx], x, rtol=3e-5, atol=1e-5) or not torch.isfinite(r).all()
        ):
            raise ValueError("Clamp or finite check")
        y = torch.stack([v.mean(0) for v in r[self.cells].split(self.sizes)]).T.reshape(
            -1, len(GROUPS), 2
        )
        # Soft population guard. Exclude clamped high-rate receptors.
        sat = torch.relu(r - 100).square().sum(0) - torch.relu(x - 100).square().sum(0)
        return y, sat * 1e-6

    def update(self):
        self.optimizer.zero_grad()
        chunks = self.X.split(3, dim=1)
        with torch.no_grad():
            outputs = [self.piece(x) for x in chunks]
            R, S = [torch.cat(parts) for parts in zip(*outputs)]
        R.requires_grad_()
        loss = objective(R, self.trials, self.variant, self.counts)
        loss["sat"] = S.mean()
        # Trust region around the parent, not zero. No v4 diagnostic feedback.
        loss["prior"] = 0.002 * sum(
            ((v - b) / scale).square().sum()
            for v, b, scale in zip(self.params, self.base, (1, 1, 10))
        )
        total = sum(loss.values())
        if not torch.isfinite(total):
            raise FloatingPointError("Nonfinite training loss")
        total.backward()
        for x, g in zip(chunks, R.grad.split(3)):
            y, sat = self.piece(x)
            torch.autograd.backward((y, sat), (g, torch.ones_like(sat) / len(R)))
            del y, sat
        norm = torch.nn.utils.clip_grad_norm_(self.params, 1.0, error_if_nonfinite=True)
        return {
            k: float(v.detach()) for k, v in dict(loss, total=total, norm=norm).items()
        }, R.detach().cpu().tolist()


def save(obj, path):
    tmp = path.with_suffix(".tmp")
    torch.save(obj, tmp)
    tmp.replace(path)


def train(args):
    if not args.smoke and not args.experimental:
        raise SystemExit("Read REPORT.md first; use --experimental for research only")
    dest = checkpoint(args.variant, args.seed)
    resume = dest.with_suffix(".resume")
    if dest.exists() and not args.smoke:
        print("Already completed:", dest)
        return
    start = time.perf_counter()
    m, p = build("cpu" if args.smoke else "cuda", 15.0)
    restore(m, "v4", args.seed)
    f = Fit(m, p, args.variant, steps=8 if args.smoke else 80)
    steps = 1 if args.smoke else 300
    best, log, i = math.inf, [], 0
    if not args.smoke:
        dest.parent.mkdir(exist_ok=True)
        if resume.exists():
            state = torch.load(resume, map_location="cpu", weights_only=True)
            m.load_state_dict(state["model"])
            f.optimizer.load_state_dict(state["optimizer"])
            best, best_weights, log, i, best_rates = (
                state[k] for k in ("best", "weights", "log", "i", "rates")
            )
    for it in range(i, steps):
        if not args.smoke and (dest.parent.parent / "STOP").exists():
            raise SystemExit("Paused; resume from last ten-step checkpoint")
        row, rates = f.update()
        log.append(row)
        if row["total"] < best:
            best = row["total"]
            best_weights = {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}
            best_rates = rates
        if row["total"] > 3 * best:
            m.load_state_dict(best_weights)
            f.optimizer.state.clear()
            for group in f.optimizer.param_groups:
                group["lr"] *= 0.5
            row["rollback"] = True
        else:
            f.optimizer.step()
        if it % 10 == 0 or it + 1 == steps:
            print(
                json.dumps(dict(it=it, elapsed=time.perf_counter() - start, best=best, **row)),
                flush=True,
            )
        if not args.smoke and (it + 1) % 10 == 0:
            save(
                {
                    "model": m.state_dict(),
                    "optimizer": f.optimizer.state_dict(),
                    "best": best,
                    "weights": best_weights,
                    "log": log,
                    "i": it + 1,
                    "rates": best_rates,
                },
                resume,
            )
    if not args.smoke:
        dest.with_suffix(".json").write_text(
            json.dumps(
                {
                    "log": log,
                    "groups": GROUPS,
                    "trials": list(f.trials),
                    "best_rates": best_rates,
                    "peak_bytes": torch.cuda.max_memory_allocated(),
                },
                indent=1,
            )
        )
        save(best_weights, dest)
        resume.unlink(missing_ok=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=("N", "B", "BF"))
    ap.add_argument("seed", type=int, choices=range(30, 35))
    ap.add_argument("--experimental", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    train(ap.parse_args())
