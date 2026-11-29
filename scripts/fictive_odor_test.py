#!/usr/bin/env python3
"""Real-fly check: odor on one antenna -> same-side DNa02 up, other side down? (runs/fictive-odor)

Rayshubskiy et al. 2024 (eLife RP102230, Fig 5A): CsChrimson in the Orco smell receptor neurons,
one antenna lit for 0.5 s; DNa02 fires more on the lit side and is hyperpolarized, its spiking
suppressed, on the other side (n = 4 flies). Here, open loop: the loop brain of
scripts/feed_closed_test.py (sugar food test settings, walking stand-in drive on DNa01/DNa02),
every receptor neuron of the Or-receptor glomeruli on one antenna driven at a fixed rate for
0.5 s, left and right alternating. Plan: runs/fictive-odor/PLAN.md.

    uv run --frozen python scripts/fictive_odor_test.py run --seed 1000
    uv run --frozen python scripts/fictive_odor_test.py summary
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/fictive-odor")
SEEDS = range(1000, 1004)
CHUNK_S = 0.02
SETTLE_S, STIM_S, GAP_S, PRE_S = 1.0, 0.5, 2.0, 0.5
TRIALS = 3  # per side, alternating left, right
BLOCKS = (("orco", 125.0), ("orco", 40.0), ("vinegar", 125.0))  # first block is judged
# --smell measured (runs/fictive-odor/PLAN-measured.md): measured receptor responses to apple
# cider vinegar (DoOR, step 4 settings) on one antenna; level = odor strength (1 = loop full)
BLOCKS_MEASURED = (("acv", 1.0), ("acv", 0.2))  # first block is judged
READ = ("DNa02", "DNa01")


def orco_glomeruli() -> list:
    """Glomeruli whose receptor names in the measured table are all Or receptors (Orco
    partners). Sensillum-named and Ir/Gr types are left out (conservative)."""
    tab = json.loads(Path("configs/circuits/orn_responses_acv_v783.json").read_text("utf-8"))
    return sorted(
        g for g, v in tab["glomeruli"].items() if all(r["receptor"].startswith("Or") for r in v)
    )


def run(seed: int, smell: str = "legacy") -> None:
    from feed_closed_test import config as loop_config
    from odor_dn_trace import MEASURED

    from fly_reembodiment import foraging
    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.pipeline import StepContext

    c = loop_config("none", seed)
    if smell == "measured":
        c.update(MEASURED)
    brain, circuit = foraging.make_brain(c, DATASET)
    sense = None
    if smell == "measured":
        from fly_reembodiment.orn import OrnSense

        sense = OrnSense(Path("configs/circuits/orn_responses_acv_v783.json"), 8.0, DATASET, {})
        sense.attach(brain, None)
    table = al.load_annotations(DATASET)
    ct = table.cell_type.fillna("")
    sim = set(brain.neuron_ids)
    dn = list(circuit["steering_ids"]["left"]) + list(circuit["steering_ids"]["right"])
    brain.set_drive_weight(dn, 2.0, label="DN background drive (walking stand-in)")
    base = dict.fromkeys(dn, float(c["dn_drive_hz"]))
    orco_types = {f"ORN_{g}" for g in orco_glomeruli()}
    stim_sets = {
        "orco": {
            s: [x for x in table.index[ct.isin(orco_types) & (table.side == s)] if x in sim]
            for s in ("left", "right")
        },
        "vinegar": {s: list(circuit["input_ids"][s]) for s in ("left", "right")},
    }
    read = {
        (t, s): [brain._index[x] for x in table.index[(ct == t) & (table.side == s)] if x in sim]
        for t in READ
        for s in ("left", "right")
    }
    out = {"seed": seed, "n_stim": {k: len(v["left"]) for k, v in stim_sets.items()}, "blocks": []}
    now = 0.0
    for kind, hz in BLOCKS if sense is None else BLOCKS_MEASURED:
        schedule = [(SETTLE_S, None)]
        for _ in range(TRIALS):
            for side in ("left", "right"):
                schedule += [(STIM_S, side), (GAP_S, None)]
        rows = []  # per chunk: stim side or None, then rates of each read group
        for dur, side in schedule:
            stim = dict(base)
            if sense is None and side is not None:
                stim |= dict.fromkeys(stim_sets[kind][side], hz)
            odor = (hz if side == "left" else 0.0, hz if side == "right" else 0.0)
            for _ in range(round(dur / CHUNK_S)):
                if sense is not None:
                    ctx = StepContext(now, CHUNK_S, None, None, None, odor=odor)
                    stim = dict(base) | sense.stimulus(ctx)
                brain.step(CHUNK_S, stim)
                now += CHUNK_S
                counts = brain.last_all_counts
                rows.append(
                    [side] + [float(np.mean(counts[idx])) / CHUNK_S for idx in read.values()]
                )
        trials = []
        n_pre, n_stim = round(PRE_S / CHUNK_S), round(STIM_S / CHUNK_S)
        k = 0
        while k < len(rows):
            if rows[k][0] is None:
                k += 1
                continue
            side = rows[k][0]
            pre = np.array([r[1:] for r in rows[k - n_pre : k]])
            dur = np.array([r[1:] for r in rows[k : k + n_stim]])
            rate = dict(
                zip(
                    [f"{t}_{s}" for t, s in read],
                    zip(pre.mean(0), dur.mean(0), strict=True),
                    strict=True,
                )
            )
            other = "right" if side == "left" else "left"
            trials.append(
                {
                    "side": side,
                    **{
                        f"{t}_{w}_{p}": round(float(rate[f"{t}_{sd}"][i]), 2)
                        for t in READ
                        for w, sd in (("ipsi", side), ("contra", other))
                        for i, p in enumerate(("pre", "stim"))
                    },
                }
            )
            k += n_stim
        block = {"kind": kind, "hz": hz, "trials": trials}
        for t in READ:
            for w in ("ipsi", "contra"):
                block[f"{t}_{w}_change"] = round(
                    float(np.mean([x[f"{t}_{w}_stim"] - x[f"{t}_{w}_pre"] for x in trials])), 2
                )
        out["blocks"].append(block)
        print(json.dumps({k: v for k, v in block.items() if k != "trials"}), flush=True)
    d = ROOT / (f"seed{seed}" if smell == "legacy" else f"{smell}{seed}")
    d.mkdir(parents=True, exist_ok=True)
    (d / "result.json").write_text(json.dumps(out, indent=1), "utf-8")


def summary(prefix: str = "seed") -> dict:
    res = {"seeds": {}, "blocks": {}}
    files = sorted(ROOT.glob(f"{prefix}*/result.json"))
    for f in files:
        r = json.loads(f.read_text("utf-8"))
        res["seeds"][r["seed"]] = {
            f"{b['kind']}{b['hz']:g}": {k: b[k] for k in b if k.endswith("_change")}
            for b in r["blocks"]
        }
    blocks = BLOCKS if prefix == "seed" else BLOCKS_MEASURED
    for kind, hz in blocks:
        key = f"{kind}{hz:g}"
        vals = [s[key] for s in res["seeds"].values()]
        res["blocks"][key] = {
            k: round(float(np.mean([v[k] for v in vals])), 2) for k in vals[0]
        } | {
            "seeds_seesaw": sum(
                v["DNa02_ipsi_change"] > 2 and v["DNa02_contra_change"] < -2 for v in vals
            )
        }
    first = f"{blocks[0][0]}{blocks[0][1]:g}"
    res["met"] = len(files) == len(SEEDS) and res["blocks"][first]["seeds_seesaw"] >= 3
    (ROOT / ("summary.json" if prefix == "seed" else f"summary-{prefix}.json")).write_text(
        json.dumps(res, indent=1), "utf-8"
    )
    print(json.dumps(res, indent=1))
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--seed", type=int, required=True)
    r.add_argument("--smell", choices=("legacy", "measured"), default="legacy")
    sm = sub.add_parser("summary")
    sm.add_argument("--prefix", default="seed")
    jb = sub.add_parser("jobs")
    jb.add_argument("--smell", choices=("legacy", "measured"), default="legacy")
    a = p.parse_args()
    if a.cmd == "run":
        run(a.seed, a.smell)
    elif a.cmd == "jobs":
        for s in SEEDS:
            print(
                f"fo{a.smell[0]}{s}|uv run --frozen python scripts/fictive_odor_test.py run "
                f"--seed {s} --smell {a.smell}"
            )
    else:
        summary(a.prefix)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
