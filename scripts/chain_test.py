#!/usr/bin/env python3
"""Direct-activation chain tests: drive a source population, read its target groups.

Three steps (runs/chain-tests/PLAN.md):

    uv run --frozen python scripts/chain_test.py resolve --output runs/chain-tests/links_resolved.json
    uv run --frozen python scripts/chain_test.py run --links runs/chain-tests/links_resolved.json \
        --condition original --seeds 200 201 --output runs/chain-tests/original-a
    uv run --frozen python scripts/chain_test.py judge --root runs/chain-tests

`resolve` turns cell types into FlyWire v783 IDs once, before any trial. `run` builds one fast
brain per process (conditions: original, shuffled, edited), and for every seed runs a baseline
trial plus one trial per link, saving every neuron's spike count. `judge` applies the plan's
pre-set rules and writes summary.json.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
STEERING = [  # DNa01 L, DNa01 R, DNa02 L, DNa02 R (as in scripts/olfactory_trace.py)
    "720575940627787609",
    "720575940644438551",
    "720575940629327659",
    "720575940604737708",
]
VINEGAR = ("DM1", "DM4", "DP1m", "DM2", "VA2", "VM2")


def _ids(table, types, side=None, prefix=False):
    ct = table.cell_type.fillna("")
    hit = ct.str.startswith(tuple(types)) if prefix else ct.isin(types)
    if side is not None:
        hit &= table.side == side
    return sorted(table.index[hit])


def resolve(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al

    t = al.load_annotations(args.dataset)
    senses = json.loads(Path("configs/circuits/senses_v783.json").read_text("utf-8"))
    groom = json.loads(Path("configs/circuits/grooming_ce_v783.json").read_text("utf-8"))
    g = {}  # named target groups
    for side, s in (("left", "L"), ("right", "R")):
        for ty in ("DNp01", "DNa01", "DNa02", "DNg13", "PFL3", "PFL2", "FB5AB"):
            g[f"{ty}_{s}"] = _ids(t, [ty], side)
        for ty in ("PFNa", "PFNm", "PFNp"):
            g[f"{ty}_{s}"] = _ids(t, [ty], side)
    g["hDeltaC"] = _ids(t, ["hDeltaC"])
    g["LNO"] = _ids(t, ["LNO1", "LNO2", "LNOa"])
    g["MN9"] = list(senses["feeding_ids"])
    g["groom"] = list(groom["readout_ids"])
    steer = ["DNa02_L", "DNa02_R", "DNa01_L", "DNa01_R", "DNg13_L", "DNg13_R"]
    links = [
        {
            "name": "L1",
            "what": "LPLC2 right -> giant fiber",
            "source": _ids(t, ["LPLC2"], "right"),
            "rate_hz": 100.0,
            "targets": ["DNp01_R", "DNp01_L"],
            "expect": ["DNp01_R"],
        },
        {
            "name": "L2",
            "what": "LC4 right -> giant fiber",
            "source": _ids(t, ["LC4"], "right"),
            "rate_hz": 100.0,
            "targets": ["DNp01_R", "DNp01_L"],
            "expect": ["DNp01_R"],
        },
        {
            "name": "L3a",
            "what": "PFL3 left -> steering DNs",
            "source": _ids(t, ["PFL3"], "left"),
            "rate_hz": 100.0,
            "targets": steer,
            "expect": "asym",
        },
        {
            "name": "L3b",
            "what": "PFL3 right -> steering DNs",
            "source": _ids(t, ["PFL3"], "right"),
            "rate_hz": 100.0,
            "targets": steer,
            "expect": "asym",
        },
        {
            "name": "L4",
            "what": "hDeltaC -> PFL3/PFL2",
            "source": g["hDeltaC"],
            "rate_hz": 100.0,
            "targets": ["PFL3_L", "PFL3_R", "PFL2_L", "PFL2_R"],
            "expect": ["PFL3_L", "PFL3_R", "PFL2_L", "PFL2_R"],
        },
        {
            "name": "L5",
            "what": "FB5AB -> PFL3/PFL2/hDeltaC",
            "source": g["FB5AB_L"] + g["FB5AB_R"],
            "rate_hz": 100.0,
            "targets": ["PFL3_L", "PFL3_R", "PFL2_L", "PFL2_R", "hDeltaC"],
            "expect": ["PFL3_L", "PFL3_R", "PFL2_L", "PFL2_R", "hDeltaC"],
        },
        {
            "name": "L6",
            "what": "vinegar ORNs (both antennae) -> FB5AB",
            "source": _ids(t, [f"ORN_{x}" for x in VINEGAR]),
            "rate_hz": 100.0,
            "targets": ["FB5AB_L", "FB5AB_R", "hDeltaC", "DNa02_L", "DNa02_R"],
            "expect": ["FB5AB_L", "FB5AB_R"],
        },
        {
            "name": "L7",
            "what": "sugar GRNs -> MN9 (positive control)",
            "source": list(senses["taste"]["sugar_ids"]),
            "rate_hz": 100.0,
            "targets": ["MN9"],
            "expect": ["MN9"],
        },
        {
            "name": "L8",
            "what": "JO-C/E right antenna -> PFN/LNO (exploratory)",
            "source": _ids(t, ["JO-C", "JO-E"], "right", prefix=True),
            "rate_hz": 100.0,
            "targets": ["PFNa_L", "PFNa_R", "PFNm_L", "PFNm_R", "PFNp_L", "PFNp_R", "LNO"],
            "expect": "explore",
        },
        {
            "name": "L9",
            "what": "JON-CE left -> grooming readouts (positive control)",
            "source": list(groom["input_ids"]),
            "rate_hz": 200.0,
            "targets": ["groom"],
            "expect": ["groom"],
        },
    ]
    if args.bg_links:
        for side, sd in (("left", "L"), ("right", "R")):
            for ty in ("Mi1", "Tm3"):
                g[f"{ty}_{sd}"] = _ids(t, [ty], side)
        g["EPG"] = _ids(t, ["EPG"])
        g["Delta7"] = _ids(t, ["Delta7"], prefix=True)
        g["PEN"] = _ids(t, ["PEN_a(PEN1)", "PEN_b(PEN2)"])
        g["PEG"] = _ids(t, ["PEG"])
        links += [
            {
                "name": "M1",
                "what": "L1 -> Mi1/Tm3 (sign inversion: expect a DROP)",
                "source": _ids(t, ["L1"]),
                "rate_hz": 100.0,
                "targets": ["Mi1_L", "Mi1_R", "Tm3_L", "Tm3_R"],
                "expect": "decrease",
                "decrease": ["Mi1_L", "Mi1_R"],
            },
            {
                "name": "M2",
                "what": "EPG driven 0.3 s, read the 0.5 s after (persistence)",
                "source": g["EPG"],
                "rate_hz": 100.0,
                "drive_s": 0.3,
                "after_s": 0.5,
                "targets": ["EPG", "Delta7", "PEN", "PEG"],
                "expect": "persist",
                "persist": ["EPG"],
            },
        ]
    used = {k for link in links for k in link["targets"]}
    out = {
        "plan": "runs/chain-tests/PLAN.md",
        "groups": {k: v for k, v in g.items() if k in used},
        "links": links,
    }
    for link in links:
        if not link["source"]:
            raise SystemExit(f"{link['name']}: no source neurons")
    for k, v in out["groups"].items():
        if not v:
            raise SystemExit(f"target group {k} is empty")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({x["name"]: len(x["source"]) for x in links}))
    print(json.dumps({k: len(v) for k, v in out["groups"].items()}))
    return 0


def _edits(dataset):
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.symmetry import (
        bilateral_balance_factors,
        ipsilateral_orn_pairs,
        one_sided_rows,
    )

    table = al.load_annotations(dataset)
    rows = al.load_rows(dataset)
    factors, _ = al.variant_factors(rows, table, "cut", 0.16, 1.0)
    del rows
    balance, _ = bilateral_balance_factors(dataset)
    pairs = ipsilateral_orn_pairs(dataset)
    keep = np.where(one_sided_rows(dataset), 0.0, 1.0)

    def apply(brain):
        brain.scale_all_weights(balance, label="bilateral type balance")
        brain.scale_connections(pairs, 1.4, label="ORN ipsi boost")
        brain.scale_all_weights(factors, label="antennal lobe cut, ORN x0.16")
        brain.scale_all_weights(keep, label="one-sided connections removed")
        brain.set_drive_weight(STEERING, 2.0, label="DN background drive")

    return apply


def run(args) -> int:
    from fly_reembodiment.brain.fast import FastBrain

    spec = json.loads(args.links.read_text("utf-8"))
    all_ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    shuffled = 1 if args.condition == "shuffled" else None
    brain = FastBrain(
        args.dataset,
        all_ids,
        seed=args.seeds[0],
        shuffled_seed=shuffled,
        allow_synthetic=args.allow_synthetic,
    )
    apply = _edits(args.dataset) if args.condition == "edited" else None
    bg = json.loads(args.background.read_text("utf-8")) if args.background else None
    args.output.mkdir(parents=True, exist_ok=False)
    links = [x for x in spec["links"] if not args.only or x["name"] in args.only]
    trials, counts = [], []
    for seed in args.seeds:
        for link in [None] + links:
            brain.reset(seed=seed)
            if apply is not None:
                apply(brain)
            stim = {}
            source = set(link["source"]) if link is not None else set()
            if bg is not None:
                quiet = [i for i in all_ids if i not in source]
                brain.set_drive_weight(quiet, bg["weight_mv"], label="background activity")
                stim.update(dict.fromkeys(quiet, bg["rate_hz"]))
            if link is not None:
                stim.update(dict.fromkeys(link["source"], link["rate_hz"]))
            if apply is not None:
                stim.update(dict.fromkeys(STEERING, 400.0))
            t0 = time.perf_counter()
            duration = args.duration
            if link is not None and "after_s" in link:
                brain.step(link["drive_s"], stim)
                if bg is not None:
                    brain.set_drive_weight(link["source"], bg["weight_mv"], label="background")
                    stim.update(dict.fromkeys(link["source"], bg["rate_hz"]))
                else:
                    stim = {k: v for k, v in stim.items() if k not in source}
                duration = link["after_s"]
            brain.step(duration, stim)
            c = brain.last_all_counts.astype(np.int32)
            counts.append(c)
            name = "baseline" if link is None else link["name"]
            trials.append(
                {
                    "seed": seed,
                    "link": name,
                    "duration_s": duration,
                    "wall_s": time.perf_counter() - t0,
                }
            )
            print(json.dumps(trials[-1] | {"total_spikes": int(c.sum())}), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    report = {
        "condition": args.condition,
        "shuffled_seed": shuffled,
        "duration_s": args.duration,
        "links_file": str(args.links),
        "background": bg,
        "engine": "fast",
        "brain": brain.metadata,
        "trials": trials,
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1, default=str), "utf-8")
    return 0


def calibrate(args) -> int:
    """Background weight so central neurons' median rate hits the target (bg-regime PLAN)."""
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import FastBrain

    t = al.load_annotations(args.dataset)
    all_ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(all_ids)}
    central = np.array([pos[x] for x in t.index[t.super_class == "central"]])
    brain = FastBrain(args.dataset, all_ids, seed=0)
    lo, hi, steps = args.lo, args.hi, []
    w = (lo + hi) / 2
    for _ in range(args.max_iter):
        brain.reset(seed=0)
        brain.set_drive_weight(all_ids, w, label="background activity")
        t0 = time.perf_counter()
        brain.step(args.duration, dict.fromkeys(all_ids, args.rate_hz))
        r = brain.last_all_counts / args.duration
        med = float(np.median(r[central]))
        steps.append(
            {
                "weight_mv": w,
                "median_central_hz": med,
                "mean_central_hz": float(r[central].mean()),
                "silent_central_fraction": float((r[central] == 0).mean()),
                "mean_all_hz": float(r.mean()),
                "wall_s": time.perf_counter() - t0,
            }
        )
        print(json.dumps(steps[-1]), flush=True)
        if abs(med - args.target_hz) <= args.tol:
            break
        lo, hi = (w, hi) if med < args.target_hz else (lo, w)
        w = (lo + hi) / 2
    ok = abs(steps[-1]["median_central_hz"] - args.target_hz) <= args.tol
    out = {
        "rate_hz": args.rate_hz,
        "weight_mv": steps[-1]["weight_mv"],
        "target_hz": args.target_hz,
        "reached": ok,
        "steps": steps,
        "plan": "runs/bg-regime/PLAN.md",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1), "utf-8")
    return 0 if ok else 1


def judge(args) -> int:
    from scipy import stats

    spec = json.loads((args.root / "links_resolved.json").read_text("utf-8"))
    ids = pd.read_csv(args.dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}
    gidx = {k: np.array([pos[x] for x in v]) for k, v in spec["groups"].items()}
    data = {}
    for folder in sorted(args.root.glob("*/report.json")):
        rep = json.loads(folder.read_text("utf-8"))
        c = np.load(folder.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(rep["condition"], t["link"], t["seed"])] = row / t.get(
                "duration_s", rep["duration_s"]
            )
    seeds = sorted({s for (_, _, s) in data})

    def rate(cond, link, group, seed):
        return float(data[(cond, link, seed)][gidx[group]].mean())

    def ci(x):
        x = np.asarray(x, float)
        if len(x) < 2 or x.std() == 0:
            return [round(float(x.mean()), 2)] * 3
        lo, hi = stats.t.interval(0.95, len(x) - 1, x.mean(), stats.sem(x))
        return [round(float(x.mean()), 2), round(float(lo), 2), round(float(hi), 2)]

    out = {"seeds": seeds, "links": {}}
    conds = sorted({c for (c, _, _) in data})
    for link in spec["links"]:
        name, res = link["name"], {"what": link["what"]}
        for cond in conds:
            if (cond, name, seeds[0]) not in data:
                continue
            res[cond] = {
                g: ci([rate(cond, name, g, s) - rate(cond, "baseline", g, s) for s in seeds])
                for g in link["targets"]
            }
        if isinstance(link["expect"], list) and "original" in res and "shuffled" in res:
            best = None
            for g in link["expect"]:
                lift = res["original"][g][0]
                wins = sum(
                    rate("original", name, g, s) > rate("shuffled", name, g, s) for s in seeds
                )
                ok = lift >= 2.0 and wins >= 7
                if best is None or (ok, lift) > (best["carries"], best["lift_hz"]):
                    best = {"group": g, "lift_hz": lift, "beats_shuffled_in": wins, "carries": ok}
            res["judged"] = best
        if link["expect"] == "decrease" and "original" in res:
            g = link["decrease"]
            drops = [
                np.mean(
                    [rate("original", "baseline", x, s) - rate("original", name, x, s) for x in g]
                )
                for s in seeds
            ]
            res["judged"] = {
                "groups": g,
                "drop_hz": ci(drops),
                "lower_in": int(sum(d > 0 for d in drops)),
                "carries": bool(np.mean(drops) >= 2.0 and sum(d > 0 for d in drops) >= 7),
            }
        if link["expect"] == "persist" and "original" in res and "shuffled" in res:
            g = link["persist"][0]
            lift = [
                rate("original", name, g, s) - rate("original", "baseline", g, s) for s in seeds
            ]
            wins = sum(rate("original", name, g, s) > rate("shuffled", name, g, s) for s in seeds)
            res["judged"] = {
                "group": g,
                "after_minus_background_hz": ci(lift),
                "higher_in": int(sum(x > 0 for x in lift)),
                "beats_shuffled_in": int(wins),
                "carries": bool(
                    np.mean(lift) >= 2.0 and sum(x > 0 for x in lift) >= 7 and wins >= 7
                ),
            }
        out["links"][name] = res
    if all(("original", n, seeds[0]) in data for n in ("L3a", "L3b")):

        def d(link, s):
            return rate("original", link, "DNa02_L", s) - rate("original", link, "DNa02_R", s)

        a = [d("L3a", s) for s in seeds]
        b = [d("L3b", s) for s in seeds]
        opposite = sum(np.sign(x) * np.sign(y) < 0 for x, y in zip(a, b, strict=True))
        out["L3_asymmetry"] = {
            "DNa02_LminusR_L3a": ci(a),
            "DNa02_LminusR_L3b": ci(b),
            "opposite_signs_in": int(opposite),
            "carries": bool(opposite >= 7),
        }
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps(out, indent=1))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("resolve")
    r.add_argument("--output", type=Path, required=True)
    r.add_argument("--bg-links", action="store_true", help="add M1/M2 (runs/bg-regime)")
    u = sub.add_parser("run")
    u.add_argument("--links", type=Path, required=True)
    u.add_argument("--condition", choices=["original", "shuffled", "edited"], required=True)
    u.add_argument("--seeds", type=int, nargs="+", required=True)
    u.add_argument("--duration", type=float, default=1.0)
    u.add_argument("--only", nargs="*", help="run only these links (checks)")
    u.add_argument("--output", type=Path, required=True)
    u.add_argument("--background", type=Path, help="calibration.json: background activity")
    u.add_argument("--allow-synthetic", action="store_true", help=argparse.SUPPRESS)
    c = sub.add_parser("calibrate")
    c.add_argument("--output", type=Path, required=True)
    c.add_argument("--target-hz", type=float, default=2.0)
    c.add_argument("--rate-hz", type=float, default=500.0)
    c.add_argument("--duration", type=float, default=0.5)
    c.add_argument("--lo", type=float, default=0.05)
    c.add_argument("--hi", type=float, default=1.5)
    c.add_argument("--tol", type=float, default=0.5)
    c.add_argument("--max-iter", type=int, default=9)
    j = sub.add_parser("judge")
    j.add_argument("--root", type=Path, required=True)
    for x in (r, u, c, j):
        x.add_argument("--dataset", type=Path, default=DATASET)
    args = p.parse_args()
    cmds = {"resolve": resolve, "run": run, "calibrate": calibrate, "judge": judge}
    return cmds[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
