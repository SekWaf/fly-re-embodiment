#!/usr/bin/env python3
"""Exploratory: which odor-driven inputs reach the steering and walking neurons? (runs/odor-dn)

Open loop, loop brain (scripts/feed_closed_test.py config, walking stand-in on DNa01/DNa02),
odor off then on (vinegar circuit inputs at 125 Hz, the loop's rate at full odor), 2 s each,
first 0.5 s left out, every neuron's rate recorded. The report lists, for DNa02/DNa01 (each
side), oDN1 (DNg97) and P9 (DNp09), the presynaptic types whose input changes most with odor
(change in rate x synapses x sign).

    uv run --frozen python scripts/odor_dn_trace.py run --seed 980
    uv run --frozen python scripts/odor_dn_trace.py report
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
ROOT = Path("runs/odor-dn")
ODOR_HZ = 125.0
DUR_S, SETTLE_S, CHUNK_S = 2.0, 0.5, 0.02
PREFIX = "seed"
TARGETS = ("DNa02", "DNa01", "DNg97", "DNp09")


MEASURED = {  # step 4 main arm (docs/tracks/smell.md): measured receptors, adaptation, gaps
    "orn_model": "measured",
    "orn_spontaneous_hz": 8.0,
    "antennal_lobe": "measured",
    "al_gap_total": 4,
    "al_feedback_scale": 0.3,
    "receptor_factor": 1.0,
}


def run(seed: int, smell: str = "legacy") -> None:
    from feed_closed_test import config as loop_config

    from fly_reembodiment import foraging
    from fly_reembodiment.pipeline import StepContext

    c = loop_config("none", seed)
    if smell == "measured":
        c.update(MEASURED)
    all_ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    brain, circuit = foraging.make_brain(c, DATASET)
    dn = list(circuit["steering_ids"]["left"]) + list(circuit["steering_ids"]["right"])
    brain.set_drive_weight(dn, 2.0, label="DN background drive")
    base = dict.fromkeys(dn, float(c["dn_drive_hz"]))
    orn = list(circuit["input_ids"]["left"]) + list(circuit["input_ids"]["right"])
    sense = None
    if smell == "measured":
        from fly_reembodiment.orn import OrnSense

        sense = OrnSense(Path("configs/circuits/orn_responses_acv_v783.json"), 8.0, DATASET, {})
        sense.attach(brain, None)
    order = [brain._index[x] for x in all_ids]
    out = {}
    for odor in (0, 1):
        acc = np.zeros(len(all_ids))
        n = 0
        for k in range(round(DUR_S / CHUNK_S)):
            if sense is None:
                stim = dict(base) | (dict.fromkeys(orn, ODOR_HZ) if odor else {})
            else:
                ctx = StepContext(k * CHUNK_S, CHUNK_S, None, None, None, odor=(odor, odor))
                stim = dict(base) | sense.stimulus(ctx)
            brain.step(CHUNK_S, stim)
            if (k + 1) * CHUNK_S <= SETTLE_S + 1e-9:
                continue
            acc += brain.last_all_counts[order]
            n += 1
        out[odor] = acc / (n * CHUNK_S)
        print(json.dumps({"seed": seed, "odor": odor}), flush=True)
    d = ROOT / (f"seed{seed}" if smell == "legacy" else f"{smell}{seed}")
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / "rates.npz", ids=np.array(all_ids), off=out[0], on=out[1])


def report() -> dict:
    from fly_reembodiment.brain import antennal_lobe as al

    table = al.load_annotations(DATASET)
    ct = table.cell_type.fillna("?")
    rows = al.load_rows(DATASET)
    rows = rows.assign(pre=rows.pre.astype(str), post=rows.post.astype(str))
    files = sorted(ROOT.glob(f"{PREFIX}*/rates.npz"))
    ids = [str(x) for x in np.load(files[0])["ids"]]
    off = np.mean([np.load(f)["off"] for f in files], axis=0)
    on = np.mean([np.load(f)["on"] for f in files], axis=0)
    rate_off = dict(zip(ids, off, strict=True))
    rate_on = dict(zip(ids, on, strict=True))
    rep = {"seeds": [f.parent.name for f in files], "targets": {}}
    for target in TARGETS:
        for side in ("left", "right"):
            members = set(table.index[(ct == target) & (table.side == side)])
            if not members:
                continue
            x = rows[rows.post.isin(members)].copy()
            sign = np.where(x.excitatory, 1.0, -1.0)
            x["d_drive"] = (
                (x.pre.map(rate_on).fillna(0) - x.pre.map(rate_off).fillna(0)) * x.synapses * sign
            )
            x["type"] = x.pre.map(ct)
            x["pre_side"] = x.pre.map(table.side)
            g = x.groupby(["type", "pre_side"]).agg(
                d_drive=("d_drive", "sum"), synapses=("synapses", "sum")
            )
            g = g.reindex(g.d_drive.abs().sort_values(ascending=False).index).head(12)
            rep["targets"][f"{target}_{side}"] = {
                "rate_off": round(float(np.mean([rate_off[m] for m in members])), 1),
                "rate_on": round(float(np.mean([rate_on[m] for m in members])), 1),
                "net_d_drive": round(float(x.d_drive.sum()), 0),
                "excit_d_drive": round(float(x.d_drive[x.d_drive > 0].sum()), 0),
                "inhib_d_drive": round(float(x.d_drive[x.d_drive < 0].sum()), 0),
                "top": [
                    {
                        "type": t,
                        "side": s,
                        "d_drive": round(float(r.d_drive), 0),
                        "synapses": int(r.synapses),
                    }
                    for (t, s), r in g.iterrows()
                ],
            }
    up = on - off
    top = np.argsort(-np.abs(up))[:40]
    rep["most_changed_neurons"] = [
        {
            "type": ct.get(ids[i], "?"),
            "side": table.side.get(ids[i], "?"),
            "off": round(float(off[i]), 1),
            "on": round(float(on[i]), 1),
        }
        for i in top
    ]
    (ROOT / f"report-{PREFIX}.json").write_text(json.dumps(rep, indent=1), "utf-8")
    print(json.dumps(rep, indent=1))
    return rep


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--seed", type=int, required=True)
    r.add_argument("--smell", choices=("legacy", "measured"), default="legacy")
    rp = sub.add_parser("report")
    rp.add_argument("--prefix", default="seed")
    a = p.parse_args()
    if a.cmd == "run":
        run(a.seed, a.smell)
    else:
        global PREFIX
        PREFIX = a.prefix
        report()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
