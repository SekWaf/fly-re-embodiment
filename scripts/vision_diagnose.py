#!/usr/bin/env python3
"""EXPLORATORY diagnosis: why does the giant fiber fire at about 100 Hz on a grey screen?

Not a registered test. Conditions (one brain, seed 950, 30 steps of 20 ms, rates over steps 10-29):
  none      no stimulus at all
  grey_t0   grey frames through FlyVis, tonic 0 Hz
  grey_t20  grey frames through FlyVis, tonic 20 Hz (the registered setting)
  grey_t20_weak  as grey_t20 but each driven event adds only 5 mV instead of forcing a spike
  random_t20     the same number of random non-optic neurons forced at 20 Hz
Reports giant-fiber (DNp01) rates, which mapped types carry nonzero rates, and the giant fiber's
presynaptic partners (up to 2 hops) with their firing in each condition.

    .venv/Scripts/python.exe scripts/vision_diagnose.py --output runs/vision-explore/diagnose
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
FLYVIS_ROOT = Path("C:/My Projects (AW)/fly-re-embodiment/data/raw/flyvis")
STEPS, FROM = 30, 10


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--per-node-rest", action="store_true")
    parser.add_argument("--only", nargs="+", default=None)
    args = parser.parse_args()
    import flygym

    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.pipeline import StepContext
    from fly_reembodiment.vision_flyvis import (
        ColumnMap,
        FlyVisClient,
        FlyVisSense,
        RateMap,
        ommatidia_uv,
    )

    omm_uv = ommatidia_uv(
        np.load(
            Path(flygym.__file__).parent / "assets/model/neuromechfly/vision/ommatidia_id_map.npy"
        )
    )
    table = al.load_annotations(DATASET)
    ct = table.cell_type.fillna("")
    gf = list(table.index[ct == "DNp01"])
    columns = ColumnMap.load(ROOT / "configs/circuits/flyvis_columns_v783.json")
    rates = RateMap.load(ROOT / "configs/circuits/flyvis_gains_v783.json")
    brain = FastBrain(DATASET, gf, seed=950)
    pos = {x: i for i, x in enumerate(brain.neuron_ids)}
    n = len(pos)
    gf_idx = np.array([pos[i] for i in gf])
    cell_type = ct.reindex(list(brain.neuron_ids)).fillna("").to_numpy()

    # GF presynaptic partners, 2 hops
    con = pd.read_parquet(
        DATASET / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity", "Excitatory"],
    ).reset_index(drop=True)
    ids_all = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    assert ids_all == list(brain.neuron_ids)
    pre, post = con.Presynaptic_Index.to_numpy(), con.Postsynaptic_Index.to_numpy()
    w = con.Connectivity.to_numpy() * np.where(con.Excitatory.to_numpy() > 0, 1, -1)
    m1 = np.isin(post, gf_idx)
    hop1 = pd.Series(w[m1], index=pre[m1]).groupby(level=0).sum()
    top1 = hop1.reindex(hop1.abs().sort_values(ascending=False).index)[:40]
    m2 = np.isin(post, top1.index.to_numpy())
    hop2 = (
        pd.Series(np.abs(w[m2]), index=pre[m2])
        .groupby(level=0)
        .sum()
        .sort_values(ascending=False)[:40]
    )
    del con

    client = FlyVisClient(root_dir=FLYVIS_ROOT)
    client.start()
    body = type("Body", (), {})()
    grey_readout = np.full((2, 721, 2), 0.5)
    body.ommatidia = lambda: grey_readout
    ctx = StepContext(0.0, 0.02, None, body, None)
    mapped_ids = [i for c in columns.cells.values() for i in c["ids"]]
    rng = np.random.default_rng(0)
    others = [i for i in brain.neuron_ids if i not in set(mapped_ids)]

    def run(name, drive_fn, weight=None):
        brain.reset(seed=950)
        if weight is not None:
            brain.set_drive_weight(list(drive_fn()), weight, label=name)
        total = np.zeros(n)
        for k in range(STEPS):
            brain.step(0.02, drive_fn())
            if k >= FROM:
                total += brain.last_all_counts
        return total / ((STEPS - FROM) * 0.02)

    out = {"conditions": {}}
    results = {}
    for name, tonic, weight in (
        ("none", None, None),
        ("grey_t0", 0.0, None),
        ("grey_t20", 20.0, None),
        ("random_t20", "random", None),
        ("grey_t20_weak", 20.0, 5.0),
    ):
        if args.only and name not in args.only:
            continue
        if tonic is None:
            drive_fn = dict
        elif tonic == "random":
            chosen = rng.choice(others, size=len(mapped_ids), replace=False).tolist()
            drive_fn = lambda c=chosen: dict.fromkeys(c, 20.0)
        else:
            rates.tonic_hz = tonic
            sense = FlyVisSense(client, columns, rates, omm_uv, per_node_rest=args.per_node_rest)
            sense.reset()
            drive_fn = lambda s=sense: s.stimulus(ctx)
            if weight is not None:
                weight_ids = list(sense.ids)

                # drive weight must be set after reset (reset restores forced weights)
                def run_weak(name=name, ids=weight_ids, w=weight, fn=drive_fn):
                    brain.reset(seed=950)
                    brain.set_drive_weight(ids, w, label=name)
                    total = np.zeros(n)
                    for k in range(STEPS):
                        brain.step(0.02, fn())
                        if k >= FROM:
                            total += brain.last_all_counts
                    return total / ((STEPS - FROM) * 0.02)

                results[name] = run_weak()
                drive_fn = None
        if name not in results:
            results[name] = run(name, drive_fn)
        r = results[name]
        driven = drive_fn() if drive_fn is not None else {}
        out["conditions"][name] = {
            "gf_rate_hz_each": r[gf_idx].round(1).tolist(),
            "driven_neurons": len(driven),
            "driven_mean_rate_hz": float(np.mean(list(driven.values()))) if driven else 0.0,
            "all_neuron_mean_rate_hz": float(r.mean()),
            "neurons_firing_over_5hz": int((r > 5).sum()),
        }
        print(name, out["conditions"][name], flush=True)

    # grey_t0: which types carry nonzero rates; grey_t20: same
    for name, tonic in (("grey_t0", 0.0), ("grey_t20", 20.0)):
        rates.tonic_hz = tonic
        sense = FlyVisSense(client, columns, rates, omm_uv, per_node_rest=args.per_node_rest)
        sense.reset()
        d = sense.stimulus(ctx)
        by_type = {}
        for t, c in columns.cells.items():
            vals = np.array([d.get(i, 0.0) for i in c["ids"]])
            by_type[t] = {
                "driven": int((vals > 0).sum()),
                "of": len(vals),
                "mean_hz": round(float(vals.mean()), 2),
            }
        out[f"{name}_types"] = by_type
    client.close()

    def partner_table(series, label):
        rows = []
        for idx, weight in series.items():
            row = {"id": brain.neuron_ids[idx], "type": cell_type[idx], label: int(weight)}
            for name, r in results.items():
                row[name] = round(float(r[idx]), 1)
            rows.append(row)
        return rows

    out["hop1_partners"] = partner_table(top1, "signed_synapses_to_GF")
    out["hop2_partners"] = partner_table(hop2, "synapses_to_hop1")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "diagnose.json").write_text(json.dumps(out, indent=1), "utf-8")
    for row in out["hop1_partners"][:20]:
        print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
