#!/usr/bin/env python3
"""Still-fly smell sides test (plan: docs/tracks/still-fly-smell-sides-PLAN.md).

Builds the brain and smell sense exactly as in a walking run's manifest, holds the fly still
(no body), sets the smell level at each antenna directly, and counts spikes in the receptor
cells, the DM1/VA2 relay cells, the turn cells (DNa01/DNa02) and the walking cells
(DNg97/DNg100) on each side.

    .venv/Scripts/python.exe scripts/still_fly_smell_sides.py \
        --manifest runs/hungry-pilot/active-24001/manifest.json --output runs/still-fly-sides
"""

import argparse
import copy
import json
import time
from pathlib import Path

import numpy as np

from fly_reembodiment import foraging
from fly_reembodiment.brain.fast import _seed
from fly_reembodiment.pipeline import StepContext

ARMS = {"none": (0, 0), "left": (1, 0), "right": (0, 1), "both": (1, 1)}


def build_assay(config, dataset):
    """Build the smell-only brain and attach the measured ORN sense without a body."""
    if config.get("senses", ["smell"]) != ["smell"] or config.get("orn_model") != "measured":
        raise ValueError("This test reproduces the measured-ORN smell-only walking setup")
    brain, circuit = foraging.make_brain(config, dataset)
    parts = foraging.make_parts(config, dataset, circuit, plume_mode=True)
    smell = [s for s in parts.senses if s.name == "smell"]
    if len(smell) != 1:
        raise ValueError("expected exactly one smell sense")
    smell = smell[0]
    smell.attach(brain, None)
    return brain, parts, smell


def reset_trial(brain, start_state, smell, start_dynamics, seed):
    brain.set_state(start_state)
    _seed(10_000 + seed)
    smell.dynamics = copy.deepcopy(start_dynamics)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--levels", type=float, nargs="+", default=[0.044, 0.17])
    p.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 17)))
    p.add_argument("--duration", type=float, default=2.0)
    p.add_argument("--arms", nargs="+", default=list(ARMS))
    p.add_argument("--set", nargs="*", default=[], metavar="KEY=JSON",
                   help="override config values, e.g. malecns_mirror_missing=false")
    p.add_argument("--save-all", action="store_true", help="save every cell's spike count")
    p.add_argument("--silence-types", nargs="*", default=[],
                   help="switch off these cell types on both sides (diagnostic)")
    p.add_argument("--scale-input", nargs="*", default=[], metavar="TYPE:SIDE:FACTOR",
                   help="diagnostic: multiply the smell input rate of one receptor type on one side, "
                        "e.g. DP1m:right:1.6")
    p.add_argument("--odor-pairs", nargs="*", default=[], metavar="L:R",
                   help="extra arms with these left:right smell levels (absolute), named L<l>_R<r>")
    a = p.parse_args(argv)
    arms = dict(ARMS)
    for pair in a.odor_pairs:
        lv, rv = (float(x) for x in pair.split(":"))
        arms[f"L{lv:g}_R{rv:g}"] = ("abs", lv, rv)
        a.arms.append(f"L{lv:g}_R{rv:g}")

    config = json.loads(a.manifest.read_text(encoding="utf-8"))["config"]
    for item in a.set:
        key, value = item.split("=", 1)
        config[key] = json.loads(value)
    dataset = Path(config["dataset_path"])
    brain, _, smell = build_assay(config, dataset)
    start_dynamics = copy.deepcopy(smell.dynamics)
    scaled = []
    for item in a.scale_input:
        typ, side, factor = item.split(":")
        ids = smell.groups[side][smell.types.index(typ)]
        if not len(ids):
            raise ValueError(f"no {typ} receptor cells on the {side}")
        scaled.append((set(ids), float(factor)))
        print(f"input x{float(factor):g} on {len(ids)} {typ} receptor cells ({side})", flush=True)
    if scaled:
        _plain = smell.stimulus

        def _scaled_stimulus(ctx):
            rates = _plain(ctx)
            for ids, factor in scaled:
                for i in ids & rates.keys():
                    rates[i] *= factor
            return rates

        smell.stimulus = _scaled_stimulus
    def _find(o, key):
        if isinstance(o, dict):
            if key in o:
                return o[key]
            for v in o.values():
                r = _find(v, key)
                if r is not None:
                    return r
        return None
    print("mirror_missing:", json.dumps(_find(getattr(brain, "metadata", {}), "mirror_missing"))[:600],
          "neurons:", len(brain.neuron_ids), flush=True)
    silenced = []
    if a.silence_types:
        from fly_reembodiment.brain import malecns as _m

        _t = _m.annotations(dataset)
        simulated = set(brain.neuron_ids)
        silenced = [i for i in _t.index[_t.type.isin(a.silence_types)] if i in simulated]
        if not silenced:
            raise ValueError("no cells of the requested types")
        brain.silence(silenced)
        print("silenced", len(silenced), "cells of", a.silence_types, flush=True)
    start_state = brain.get_state()

    from fly_reembodiment.brain import malecns

    table = malecns.annotations(dataset)
    index = {cell: i for i, cell in enumerate(brain.neuron_ids)}

    def group(mask):
        out = {}
        for side in ("left", "right"):
            ids = [i for i in table.index[mask & (table.side == side)] if i in index]
            out[side] = np.array([index[i] for i in ids], dtype=np.int64)
        return out

    ctype = table.cell_type.fillna("")
    groups = {
        "receptor": group(ctype.str.startswith("ORN_")),
        "receptor_DM1_VA2": group(ctype.isin(["ORN_DM1", "ORN_VA2"])),
        "relay_DM1_VA2": group(ctype.isin(["DM1_lPN", "VA2_adPN"])),
        "turn": group(table.type.isin(["DNa01", "DNa02"])),
        "DNa02": group(table.type.eq("DNa02")),
        "walk": group(table.type.isin(["DNg97", "DNg100"])),
        "receptor_DP1m": group(ctype.eq("ORN_DP1m")),
        "CB0683": group(table.type.eq("CB0683")),
    }
    # the mirrored right CB0683 (owner 2026-12-06) is not in the published table
    for mirrored in ("9000527409", 9000527409):
        if mirrored in index:
            groups["CB0683"]["right"] = np.append(groups["CB0683"]["right"], index[mirrored]).astype(np.int64)
    sizes = {k: {s: int(len(v[s])) for s in v} for k, v in groups.items()}
    print("group sizes", sizes, flush=True)

    dt = float(config.get("coupling_s", 0.02))
    steps = int(round(a.duration / dt))
    rows, all_counts = [], []
    a.output.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for level in a.levels:
        for seed in a.seeds:
            for arm in a.arms:
                lf, rf = arms[arm][-2:]
                if arms[arm][0] == "abs":
                    lf, rf = lf / level, rf / level
                reset_trial(brain, start_state, smell, start_dynamics, seed)
                counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
                for k in range(steps):
                    ctx = StepContext(k * dt, dt, None, None, None, (lf * level, rf * level))
                    brain.step(dt, smell.stimulus(ctx))
                    counts += brain.last_all_counts
                row = {"level": level, "seed": seed, "arm": arm}
                for name, g in groups.items():
                    for side in ("left", "right"):
                        row[f"{name}_{side}"] = int(counts[g[side]].sum())
                rows.append(row)
                if a.save_all:
                    all_counts.append(counts.astype(np.int32))
                print(json.dumps(row), f"{time.time() - t0:.0f}s", flush=True)
    # Replicate check: the first trial again must give identical counts.
    first = rows[0]
    reset_trial(brain, start_state, smell, start_dynamics, first["seed"])
    lf, rf = ARMS[first["arm"]]
    counts = np.zeros(len(brain.neuron_ids), dtype=np.int64)
    for k in range(steps):
        ctx = StepContext(k * dt, dt, None, None, None, (lf * first["level"], rf * first["level"]))
        brain.step(dt, smell.stimulus(ctx))
        counts += brain.last_all_counts
    replicate = all(
        int(counts[g[side]].sum()) == first[f"{name}_{side}"]
        for name, g in groups.items() for side in ("left", "right")
    )
    print("replicate identical:", replicate, flush=True)
    (a.output / "trials.json").write_text(
        json.dumps({"manifest": str(a.manifest), "sizes": sizes, "duration_s": a.duration,
                    "replicate_identical": replicate, "silenced_types": a.silence_types,
                    "silenced_cells": len(silenced),
                    "scale_input": a.scale_input, "rows": rows}, indent=1),
        encoding="utf-8",
    )
    if a.save_all:
        np.savez_compressed(
            a.output / "all_counts.npz",
            counts=np.array(all_counts),
            neuron_ids=np.array([str(i) for i in brain.neuron_ids]),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
