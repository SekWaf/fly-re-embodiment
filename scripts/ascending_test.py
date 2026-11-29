#!/usr/bin/env python3
"""Ascending-neuron state input: walking -> DNa01/02, turning -> compass (runs/ascending-walk, runs/ascending-compass).

    uv run --frozen python scripts/ascending_test.py run --brain loop --output runs/ascending/loop
    uv run --frozen python scripts/ascending_test.py judge --root runs/ascending
    uv run --frozen python scripts/ascending_test.py trace --root runs/ascending

Brains: loop (the closed loop's edited brain), source (unedited), shuffled (unedited, connectivity shuffled).
Pre-registered rules are in the two PLAN.md files and are applied here unchanged.
"""

import argparse
import json
import math
import time
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
SEEDS = list(range(900, 908))
DURATION = 1.5
HZ = 100.0
STANDIN_HZ, STANDIN_MV = 400.0, 2.0
PHASE_INDEX = (0, 8)  # held headings: ring positions 0 and 8 (opposite sides)


def loop_config(seed: int) -> dict:
    """The closed loop's brain settings (feed_closed_test.py)."""
    c = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    c.update(
        engine="fast",
        seed=seed,
        brain_balance=True,
        ipsi_boost=1.4,
        antennal_lobe="cut",
        receptor_factor=0.16,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        drop_one_sided=True,
    )
    return c


def trial_plan(cmap) -> list:
    """(name, kind, heading_index, turn_side). kind: base rest walk walk400 standin bump."""
    plan = [("base", "base", None, None), ("rest", "rest", None, None)]
    plan += [("walk", "walk", None, None), ("walk400", "walk400", None, None)]
    plan.append(("standin", "standin", None, None))
    for h in PHASE_INDEX:
        for side in (None, "left", "right"):
            plan.append((f"bump{h}_{side or 'none'}", "bump", h, side))
    return plan


def groups(table):
    ct = table.cell_type.fillna("")
    g = {
        "dn": sorted(table.index[ct.isin(["DNa01", "DNa02"])]),
        "epg": sorted(table.index[ct == "EPG"]),
    }
    for side in ("left", "right"):
        g[f"pen_{side}"] = sorted(table.index[ct.str.startswith("PEN") & (table.side == side)])
    return g


def run(args) -> int:
    from fly_reembodiment import ascending
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass
    from fly_reembodiment.brain.fast import FastBrain

    table = al.load_annotations(DATASET)
    rows = al.load_rows(DATASET)
    cx = set(table.index[table.cell_class == "CX"])
    cmap = compass.build_compass_map(table, rows[rows.pre.isin(cx) & rows.post.isin(cx)])
    del rows
    an = ascending.match_ascending(table)
    g = groups(table)
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    if args.brain == "loop":
        from fly_reembodiment import foraging

        brain, _ = foraging.make_brain(loop_config(SEEDS[0]), DATASET)
    else:
        brain = FastBrain(
            DATASET, ids, seed=SEEDS[0], shuffled_seed=1 if args.brain == "shuffled" else None
        )
    args.output.mkdir(parents=True, exist_ok=False)
    plan = trial_plan(cmap)
    trials, counts = [], []

    def side_ids(grp, s):
        return an[grp][s]

    for seed in SEEDS:
        for name, kind, h, side in plan:
            brain.reset(seed=seed)
            if kind == "standin":
                brain.set_drive_weight(g["dn"], STANDIN_MV, label="stand-in")
            stim = {}
            walk_hz = {"walk": HZ, "walk400": 4 * HZ}.get(kind)
            if kind == "bump":
                walk_hz = HZ
            if walk_hz:
                for s in ("left", "right"):
                    stim.update(dict.fromkeys(side_ids("walk", s), walk_hz))
            if kind == "rest":
                for s in ("left", "right"):
                    stim.update(dict.fromkeys(side_ids("rest", s), HZ))
            if kind == "standin":
                stim.update(dict.fromkeys(g["dn"], STANDIN_HZ))
            if kind == "bump":
                stim.update(cmap.bump(float(cmap.phase_rad[h]), HZ))
                if side is not None:  # ipsilateral side full, the other silent
                    stim.update(dict.fromkeys(side_ids("turn", side), HZ))
            t0 = time.perf_counter()
            brain.step(DURATION, stim)
            counts.append(brain.last_all_counts.astype(np.int32))
            trials.append(
                {
                    "seed": seed,
                    "trial": name,
                    "driven": len(stim),
                    "wall_s": time.perf_counter() - t0,
                }
            )
            print(json.dumps(trials[-1]), flush=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.stack(counts))
    report = {
        "brain": args.brain,
        "duration_s": DURATION,
        "hz": HZ,
        "an_sizes": {k: {s: len(v) for s, v in d.items()} for k, d in an.items()},
        "phase_rad_ring": [float(x) for x in cmap.phase_rad],
        "trials": trials,
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1), "utf-8")
    return 0


def _wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def load(root: Path):
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(DATASET)
    g = groups(table)
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    pos = {x: i for i, x in enumerate(ids)}
    data = {}
    for folder in sorted(root.glob("*/report.json")):
        rep = json.loads(folder.read_text("utf-8"))
        c = np.load(folder.parent / "counts.npz")["counts"]
        for t, row in zip(rep["trials"], c, strict=True):
            data[(rep["brain"], t["seed"], t["trial"])] = row / rep["duration_s"]
    return table, g, pos, data, rep


def judge(args) -> int:
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain import compass

    table, g, pos, data, rep = load(args.root)
    ring = np.array(rep["phase_rad_ring"])
    rows = al.load_rows(DATASET)
    cx = set(table.index[table.cell_class == "CX"])
    cmap = compass.build_compass_map(table, rows[rows.pre.isin(cx) & rows.post.isin(cx)])
    del rows
    idx = {k: np.array([pos[x] for x in v]) for k, v in g.items()}
    brains = sorted({k[0] for k in data})
    seeds = sorted({k[1] for k in data})
    ring = cmap.phase_rad

    def dn(b, s, trial):
        return float(data[(b, s, trial)][idx["dn"]].mean())

    out = {"seeds": seeds, "brains": brains, "walk": {}, "compass": {}}
    for b in brains:
        d = {
            t: [dn(b, s, t) for s in seeds] for t in ("base", "rest", "walk", "walk400", "standin")
        }
        d["walk_minus_rest"] = [w - r for w, r in zip(d["walk"], d["rest"], strict=True)]
        d["walk_minus_base"] = [w - r for w, r in zip(d["walk"], d["base"], strict=True)]
        d["standin_minus_base"] = [w - r for w, r in zip(d["standin"], d["base"], strict=True)]
        out["walk"][b] = {k: [round(x, 2) for x in v] for k, v in d.items()}
    L = out["walk"]["loop"]
    a1 = sum(x >= 5 for x in L["walk_minus_rest"]) >= 7
    a2 = np.median(L["walk_minus_base"]) >= 0.5 * np.median(L["standin_minus_base"])
    med_loop = float(np.median(L["walk_minus_rest"]))
    med_shuf = float(np.median(out["walk"]["shuffled"]["walk_minus_rest"]))
    a3 = med_loop >= 5 and med_shuf < 0.5 * med_loop
    out["walk_rules"] = {
        "A1": bool(a1),
        "A2": bool(a2),
        "A3": bool(a3),
        "median_walk_minus_rest_loop": med_loop,
        "median_walk_minus_rest_shuffled": med_shuf,
        "median_standin_minus_base_loop": float(np.median(L["standin_minus_base"])),
        "MET": bool(a1 and a2 and a3),
    }
    # compass
    undriven_cache = {}
    for h in PHASE_INDEX:
        driven = set(cmap.bump(float(ring[h]), HZ))
        undriven_cache[h] = [i for i, x in enumerate(g["epg"]) if x not in driven]
    epg_ix = idx["epg"]
    epg_phase = np.array([ring[cmap.group[x]] for x in g["epg"]])

    def phase(b, s, trial, h):
        rate = data[(b, s, trial)][epg_ix]
        sel = undriven_cache[h]
        r = rate[sel]
        if r.mean() < 1.0:
            return None
        z = (r * np.exp(1j * epg_phase[sel])).sum()
        return float(np.angle(z))

    def pen_lr(b, s, trial):
        d = data[(b, s, trial)]
        return float(d[idx["pen_left"]].mean() - d[idx["pen_right"]].mean())

    for b in brains:
        res = {}
        for h in PHASE_INDEX:
            ds, signal, pens = [], 0, []
            for s in seeds:
                pl = phase(b, s, f"bump{h}_left", h)
                pr = phase(b, s, f"bump{h}_right", h)
                pens.append(pen_lr(b, s, f"bump{h}_left") - pen_lr(b, s, f"bump{h}_right"))
                if pl is not None and pr is not None:
                    signal += 1
                    ds.append(math.degrees(_wrap(pr - pl)))
            res[h] = {
                "seeds_with_signal": signal,
                "d_deg": [round(x, 1) for x in ds],
                "positive": int(sum(x > 0 for x in ds)),
                "median_d": float(np.median(ds)) if ds else None,
                "pen_LminusR_left_turn_minus_right_turn_Hz": round(float(np.mean(pens)), 3),
            }
        out["compass"][b] = res
    b1 = all(
        r["seeds_with_signal"] >= 7
        and r["positive"] >= 7
        and r["median_d"] is not None
        and r["median_d"] >= 10
        for r in out["compass"]["loop"].values()
    )

    def med_abs(b):
        v = [abs(x) for r in out["compass"][b].values() for x in r["d_deg"]]
        return float(np.median(v)) if v else 0.0

    med_l = [r["median_d"] for r in out["compass"]["loop"].values() if r["median_d"] is not None]
    b2 = b1 and med_abs("shuffled") < 0.5 * (np.mean(med_l) if med_l else 1e9)
    out["compass_rules"] = {"B1": bool(b1), "B2": bool(b2), "MET": bool(b1 and b2)}
    (args.root / "summary.json").write_text(json.dumps(out, indent=1), "utf-8")
    print(json.dumps({k: out[k] for k in ("walk_rules", "compass_rules")}, indent=1))
    print(json.dumps(out["compass"], indent=1))
    print(json.dumps(out["walk"], indent=1))
    return 0


def trace(args) -> int:
    """Where does the AN signal stop? Rates of the types the driven groups feed, walk and turn trials."""
    from fly_reembodiment import ascending
    from fly_reembodiment.brain import antennal_lobe as al

    table, _g, pos, data, _rep = load(args.root)
    rows = al.load_rows(DATASET)
    an = ascending.match_ascending(table)
    ct = table.cell_type.fillna("")
    seeds = sorted({k[1] for k in data})
    report = {}
    for brain in sorted({k[0] for k in data}):
        for label, grp, trial, ref in (
            ("walk", "walk", "walk", "base"),
            ("rest", "rest", "rest", "base"),
            ("turn_left", "turn", "bump0_left", "bump0_none"),
        ):
            src = set(an[grp]["left"]) | set(an[grp]["right"])
            sub = rows[rows.pre.isin(src)]
            by_post = sub.groupby("post").synapses.sum()
            totin = rows[rows.post.isin(by_post.index)].groupby("post").synapses.sum()
            frac = (by_post / totin).sort_values(ascending=False)
            stage1 = pd.DataFrame(
                {
                    "type": ct.reindex(frac.index).values,
                    "side": table.side.reindex(frac.index).values,
                    "frac_of_input": frac.values,
                    "synapses": by_post.reindex(frac.index).values,
                },
                index=frac.index,
            )
            stage1 = stage1[~stage1.index.isin(src)]
            stage1["rate"] = [
                float(np.mean([data[(brain, s, trial)][pos[i]] for s in seeds]))
                for i in stage1.index
            ]
            stage1["rate_ref"] = [
                float(np.mean([data[(brain, s, ref)][pos[i]] for s in seeds])) for i in stage1.index
            ]
            direct = {
                t: {
                    "neurons": int((ct == t).sum()),
                    "downstream_neurons_in_stage1": int((stage1.type == t).sum()),
                }
                for t in ("DNa01", "DNa02", "EPG", "PEN_a(PEN1)", "PEN_b(PEN2)", "PFL3")
            }
            report[f"{brain}/{label}"] = {
                "driven_neurons": len(src),
                "driven_rate_mean_Hz": float(
                    np.mean([data[(brain, s, trial)][[pos[i] for i in src]].mean() for s in seeds])
                ),
                "stage1_postsynaptic_neurons": len(stage1),
                "stage1_with_rate_gt_1Hz_above_ref": int(
                    ((stage1.rate - stage1.rate_ref) > 1).sum()
                ),
                "stage1_mean_rate_Hz": float(stage1.rate.mean()),
                "stage1_mean_rate_ref_Hz": float(stage1.rate_ref.mean()),
                "stage1_top_types_by_rate_gain": (
                    stage1.assign(gain=stage1.rate - stage1.rate_ref)
                    .groupby("type")
                    .agg(n=("gain", "size"), gain=("gain", "mean"), frac=("frac_of_input", "mean"))
                    .sort_values("gain", ascending=False)
                    .head(10)
                    .round(3)
                    .reset_index()
                    .to_dict("records")
                ),
                "direct_targets_in_stage1": direct,
                "max_input_fraction_to_DNa01_02_EPG_PEN": {
                    t: float(
                        stage1[stage1.type.fillna("").str.startswith(t)].frac_of_input.max()
                        if (stage1.type.fillna("").str.startswith(t)).any()
                        else 0.0
                    )
                    for t in ("DNa01", "DNa02", "EPG", "PEN")
                },
            }
            print(label, brain, json.dumps(report[f"{brain}/{label}"])[:1500], flush=True)
    (args.root / "trace.json").write_text(json.dumps(report, indent=1), "utf-8")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--brain", choices=("loop", "source", "shuffled"), required=True)
    r.add_argument("--output", type=Path, required=True)
    for name in ("judge", "trace"):
        j = sub.add_parser(name)
        j.add_argument("--root", type=Path, required=True)
    args = p.parse_args()
    return {"run": run, "judge": judge, "trace": trace}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
