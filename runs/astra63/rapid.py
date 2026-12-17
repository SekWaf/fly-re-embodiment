"""Training-only local relaxation. All evaluations use the complete recurrent brain.

In each clamp condition retain the signed *synaptic currents* from cells outside
selected paths at their last whole-network values. Re-solve coupled interior,
fit shared parameters on that surrogate, put those parameters back in full map.
"""

from runtime import HERE, checkpoint, torch

# isort: split
import argparse
import json
import time

import numpy as np
from focus import GROUPS, graph, groups, training


def state(name):
    path = checkpoint("v4", int(name)) if str(name).isdigit() else HERE / f"{name}.pt"
    return torch.load(path, map_location="cpu", weights_only=True)


def make_readouts(p, ix):
    where = {c: j for j, c in enumerate(ix)}
    rec = groups(p)
    pool = np.zeros((2 * len(GROUPS), len(ix)), np.float32)
    for j, g in enumerate(rec.values()):
        pool[j, [where[c] for c in g]] = 1 / len(g)
    return torch.from_numpy(pool), torch.tensor([len(g) for g in rec.values()]).view(-1, 2, 1)


def summarize(Y, cnt):
    rates = dict(zip(GROUPS, Y))
    sums = dict(zip(GROUPS, (Y * cnt).sum(1)))

    def pair(name):
        return rates[name][0] - rates[name][1]

    return {
        "yaw": 4 * pair("DNa02") + pair("DNa01"),
        "lean": pair("DNa02"),
        "rrn": rates["CL249"].mean(0),
        "speed": (sums["DNg97"] + sums["DNg100"]) * 7 / (4 * 6.296875),
        "ext": sums["MN9"] + sums["MN4a"] + sums["MN6"],
        "neck": sums["CvN7"],
        "pump": sums["MN11D"] + sums["MN11V"],
    }


class Workspace:
    def __init__(self, args):
        w, p = graph()
        ix = np.load(HERE / "selected.npy")
        assert not np.intersect1d(ix, p.inputs).size
        self.paths = ix
        self.wide = getattr(args, "wide", False)
        self.perturb = getattr(args, "perturb", False)
        self.trials = list(training(p, self.wide, self.perturb))
        self.pool, self.cnt = make_readouts(p, ix)
        self.parent = state(args.parent)
        self.ref = state(args.ref)
        self.start = state(args.start)
        # Freeze olfactory encoding, including relay and Kenyon cells. No fitting
        # changes to single edges, or separate gains assigned to individual sides.
        protected = p.index[
            (w.table["class"].fillna("").isin(["ALLN", "ALPN", "Kenyon_Cell"]))
            | np.char.startswith(p.typ, "LH")
            | np.char.startswith(p.typ, "MBON")
        ]
        forbidden = np.unique(w.type_index[p.positions(protected)])
        selected = np.unique(w.type_index[ix])
        self.var = np.setdiff1d(selected, forbidden)
        self.ti = torch.from_numpy(w.type_index[ix])
        self.names = [w.types[i] for i in self.var]
        self.sub = w.W[ix][:, ix].tocsr()
        self.A = torch.sparse_csr_tensor(
            self.sub.indptr, self.sub.indices, self.sub.data, size=self.sub.shape
        )
        self.AT = self.A.transpose(0, 1).to_sparse_csr()
        self.args = args
        # Boundary depends on reference checkpoint and sensory trial only.
        R = np.load(HERE / f"{args.ref}.fields.npy", mmap_mode="r")[args.frame]
        external = self.ref["log_out"].exp().numpy()[w.type_index, None] * R
        external[ix] = 0
        self.bound = torch.from_numpy(w.W[ix] @ external)
        self.init = torch.tensor(R[ix])
        print("boundary", self.bound.shape, len(self.var), "free types", flush=True)
        A, AT = self.A, self.AT

        class Mul(torch.autograd.Function):
            @staticmethod
            def forward(ctx, x):
                return torch.mm(A, x)

            @staticmethod
            def backward(ctx, g):
                return torch.mm(AT, g.contiguous())

        self.spmm = Mul.apply
        self.keys = ["log_gain", "log_out", "bias"]
        self.scales = torch.tensor([[1.0], [1.0], [10.0]])
        self.delta = torch.nn.Parameter(
            torch.stack([self.start[k][self.var] - self.parent[k][self.var] for k in self.keys])
            / self.scales
        )
        self.base = torch.stack([self.parent[k] for k in self.keys])
        with torch.no_grad():
            if args.start == args.parent and not getattr(args, "continue_fit", False):
                for j, g in enumerate(self.names):
                    for t, hz in [("LAL138", 31), ("ER1", 4.5), ("ER3a", 5.2), ("CL249", 6)]:
                        if g == t or g.startswith(t + "_"):
                            self.delta[2, j] = hz / 10.0

    def params(self):
        return self.base.index_add(1, torch.as_tensor(self.var), self.delta * self.scales)

    def snapshot(self):
        return self.parent | dict(zip(self.keys, self.params().detach().clone()))

    def relax(self):
        gain, out, bias = self.params()[:, self.ti, None].unbind()
        gain = gain.exp()
        out = out.exp()
        constant = bias + gain * self.bound
        r = self.init
        # Damped fixed-point iteration in rate space. Not a new dynamical
        # equation for the fly. Small derivative through inactive cells.
        for step in range(self.args.relax):
            u = constant + gain * self.spmm(r * out)
            v = u.clamp(0, 200) + 0.035 * (u - u.detach())
            r = r + 0.55 * (v - r)
        return (self.pool @ r).view(len(GROUPS), 2, -1), r

    def objective(self, Y, R):
        s = summarize(Y, self.cnt)
        rates = dict(zip(GROUPS, Y))

        def sq(x):
            return x.square().mean()

        def under(x):
            return sq(torch.relu(x))

        # [2:14] no legs then legs; each block 60,120 x 0,.16,.36
        def wind(x):
            return x[..., 2:14].reshape(*x.shape[:-1], 2, 2, 3)

        def taste(x):
            a = torch.cat([x[..., 14:22], x[..., 40:48]], -1) if self.wide else x[..., 14:22]
            return a.reshape(*x.shape[:-1], -1, 4)

        def dry(x):
            return torch.cat([x[:14], x[22:40]]) if self.wide else x[:14]

        def rest(t):
            return rates[t][:, 0].mean()

        terms = {}
        terms["rest"] = sq(
            torch.stack(
                [
                    (rest(t) - x) / sd
                    for t, x, sd in [
                        ("DNa02", 19, 4),
                        ("CL249", 6, 2),
                        ("LAL138", 31, 10),
                        ("ER1", 4.5, 1.7),
                        ("ER3a", 5.2, 2.7),
                    ]
                ]
            )
        )
        terms["fictive"] = sq(
            ((Y[:2, :, 1] - Y[:2, :, 0]) - torch.tensor([[14.0, 3.0], [5.0, -5.0]])) / 3
        )
        for t in ("ER1", "ER3a"):
            ring = wind(rates[t])[:, :, :, 0]
            terms[t] = under(1 + ring[0] - rest(t)) + under(1 + rest(t) - ring[1])
        pf = wind(rates["PFNa"])[:, :, :, 0]
        terms["pfn"] = under(1 + pf[1, :, 0] - pf[0, :, 0]) + under(1 + pf[0, :, 1] - pf[0, :, 0])
        yaw = wind(s["yaw"])
        speed = wind(s["speed"])
        scale = getattr(self.args, "turn_scale", 1.0)
        goal = torch.tensor([[36.0], [24.0]]) * scale
        terms["on"] = sq((yaw[:, :, 1:] - goal) / 9)
        terms["off"] = sq(yaw[:, :, 0] / 7)
        terms["walk"] = sq((speed - torch.tensor([6.0, 7.115, 7.115])) / 1.5) + sq(
            (wind(s["rrn"])[:, :, 1:] - 11.8) / 3
        )
        terms["stop"] = under(taste(s["speed"]) - 0.5)
        for k in ("ext", "neck"):
            terms[k] = under((40 - taste(s[k])) / 10) + under((dry(s[k]) - 5) / 6)
        terms["pump"] = (
            under((22 - taste(s["pump"])[:, 2:]) / 5)
            + under((dry(s["pump"]) - 4) / 4)
            + under((taste(s["pump"])[:, :2] - 4) / 4)
        )
        if self.wide:
            # Fig. 5D pooled absolute magnitudes by eye; no lateral readout in the body.
            angle = s["yaw"][22:40].view(6, 3)
            targets = torch.tensor([14.0, 27.0, 36.0, 18.0, -36.0, -24.0]) * scale
            terms["oblique"] = 2 * sq((angle[:, 1:] - targets[:, None]) / 9) + sq(angle[:, 0] / 6)
            terms["pace"] = sq((s["speed"][22:40].view(6, 3) - torch.tensor([6.0, 7.0, 7.0])) / 1.5)
            # Borrowed aggregate velocity ratio from Thoma et al. 2016 Fig 6i;
            # population reduction does NOT establish an isolated tarsal velocity.
            terms["stop"] = sq((taste(s["speed"])[:, :2] - 2.1) / 1.0) + under(
                taste(s["speed"])[:, 2:] - 0.3
            )
            terms["no_turn_eating"] = sq(taste(s["yaw"])[:, 2:] / 10.0)
        if getattr(self.args, "guard", False):
            # Bound the local loop gain changes; penalize sensory-free yaw,
            # excessive evoked motor activity and brittle differential responses.
            terms["loop"] = 0.3 * torch.relu(self.delta[0] + self.delta[1] - 2.5).square().sum()
            terms["yaw0"] = sq(s["yaw"][0] / 3.0)
            terms["tone"] = (
                under((s["ext"] - 110) / 25)
                + under((s["neck"] - 75) / 20)
                + under((s["pump"] - 65) / 20)
            )
            terms["contrast"] = under((22.0 - (yaw[:, :, 1:] - yaw[:, :, :1])) / 6.0)
        if self.perturb:
            terms["jo_off"] = sq(s["yaw"][48:] / 2.0) + sq(s["lean"][48:] / 1.0)
            terms["recurrent"] = 4 * under(self.delta[0] + self.delta[1] - 0.15)
            terms["leg_turn"] = under((taste(s["yaw"])[:, :2].abs() - 25) / 12.0)
        terms["prior"] = self.args.prior * self.delta.square().sum()
        terms["sat"] = 0.000002 * torch.relu(R - 100).square().sum(0).mean()
        return terms, s


def fit(args):
    start = time.time()
    f = Workspace(args)
    opt = torch.optim.Adam([f.delta], lr=args.lr)
    best = np.inf
    log = []
    print("setup", time.time() - start)
    for i in range(args.iters + 1):
        opt.zero_grad()
        Y, R = f.relax()
        terms, s = f.objective(Y, R)
        loss = sum(terms.values())
        score = loss.item()
        if score < best:
            best = score
            best_delta = f.delta.detach().clone()
            weights = f.snapshot()
        if i % 25 == 0 or i == args.iters:
            entry = {
                "i": i,
                "seconds": round(time.time() - start, 2),
                "best": round(best, 4),
                "loss": {k: round(v.item(), 4) for k, v in terms.items()},
                "reads": {k: v.detach().numpy().round(3).tolist() for k, v in s.items()},
            }
            log.append(entry)
            print(
                i,
                entry["seconds"],
                round(score, 3),
                entry["best"],
                entry["loss"],
                "yaw",
                np.round(entry["reads"]["yaw"][2:8], 2),
                flush=True,
            )
            torch.save(weights, HERE / f"{args.out}.pt")
            (HERE / f"{args.out}.json").write_text(json.dumps({"args": vars(args), "log": log}))
        if not np.isfinite(score) or score > 3 * best:
            with torch.no_grad():
                f.delta.copy_(best_delta)
            opt = torch.optim.Adam([f.delta], lr=opt.param_groups[0]["lr"] * 0.5)
            continue
        loss.backward()
        torch.nn.utils.clip_grad_norm_([f.delta], 3.0)
        opt.step()
        if (HERE / "STOP").exists():
            break
    print(
        "largest",
        [
            (f.names[j], best_delta[:, j].numpy().round(2))
            for j in best_delta.abs().max(0).values.topk(10).indices
        ],
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--parent", default="30")
    ap.add_argument("--ref")
    ap.add_argument("--start")
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--iters", type=int, default=300)
    ap.add_argument("--lr", type=float, default=0.035)
    ap.add_argument("--prior", type=float, default=0.002)
    ap.add_argument("--relax", type=int, default=18)
    a = ap.parse_args()
    a.ref = a.ref or a.parent
    a.start = a.start or a.ref
    fit(a)
