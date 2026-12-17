"""Run Stage B with the existing restored-state Roadrunner held-still trial."""

import copy
import os
from pathlib import Path
import sys
import time

import numpy as np

from anchor import HOLD_DURATION, HOLD_HZ, hold_input, hold_sources
from support import (COMMAND, HOLD_SEEDS, HUNGRY_MANIFEST, RESULTS, ROOT, RRN, RRN_SOURCE,
                     SIDES, load_json, load_module, model_source, staggered_start, write_json)


def main():
    from fly_reembodiment import slots

    os.chdir(ROOT)
    if os.environ.get("FLY_BRAIN_SLOTS") == "0":
        raise ValueError("Stage B requires shared brain slots")
    out = RESULTS / "hold"
    pending = []
    for seed in HOLD_SEEDS:
        path = out / f"{seed}.json"
        if path.exists():
            hold_input(path, seed)
        else:
            pending.append((seed, path))
    if not pending:
        return
    os.environ["FLY_BRAIN_MAX_CONCURRENT"] = "1"
    slots.STAGGER_S = 120
    if sys.platform == "win32":
        import psutil

        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    predecessor = ROOT / "runs/rrn-rest/run.py"
    rest = load_module("speed_anchor_rrn_rest", predecessor)
    config = load_json(HUNGRY_MANIFEST)["config"]
    config["resting_firing"] = [{"type": "CB0257", "hz": HOLD_HZ, "source": RRN_SOURCE}]
    dataset = Path(config["dataset_path"])
    table = rest.malecns.annotations(dataset)
    groups = rest.groups_for(table)
    for name, cells in (COMMAND | {"RRN": RRN}).items():
        if any(groups[name][side] != [cell] for side, cell in cells.items()):
            raise ValueError(f"Unexpected Stage B identities for {name}")
    with staggered_start():
        slots.acquire_brain_slot("speed anchor hold", min_free_gb=18)
        if slots._free_gb() < 18:
            raise RuntimeError("Stage B requires 18 GiB available at start")
    brain, parts, smell = rest.build_assay(config, dataset)
    resting = [part for part in parts.senses if part.name == "resting_firing"]
    for part in resting:
        rest.attach(part, brain, None)
    if len(resting) != 1:
        raise ValueError("Missing the Stage B Roadrunner resting-firing sense")
    speed = parts.speed
    expected = {cell for pair in COMMAND.values() for cell in pair.values()}
    if set(speed.readout_ids) != expected or speed.span_hz != 25.0:
        raise ValueError("Manifest speed decoder differs from the held-still assay")
    positions = {cell: i for i, cell in enumerate(brain.neuron_ids)}
    for name, mask in {"ORN": table.cell_type.str.startswith("ORN_", na=False),
                       "ORN_DM1_VA2": table.cell_type.isin(("ORN_DM1", "ORN_VA2"))}.items():
        groups[name] = {side: list(table.index[mask & table.side.eq(side)]) for side in SIDES}
    indices = {name: {side: np.array([positions[cell] for cell in ids], dtype=np.int64)
                      for side, ids in sides.items()} for name, sides in groups.items()}
    indices["command"] = {cell: positions[cell] for cell in speed.readout_ids}
    dynamics = copy.deepcopy(smell.dynamics)
    start = brain.get_state()
    sources, source = hold_sources(), model_source()
    for seed, path in pending:
        started = time.perf_counter()
        trial = rest.trial(brain, smell, speed, start, dynamics, indices, seed=seed, arm="none",
                           hz=HOLD_HZ, duration=HOLD_DURATION, dt=float(config["coupling_s"]))
        write_json(path, trial | {"cells": {name: groups[name] for name in (*COMMAND, "RRN")},
                                  "resting_firing": rest.ledger(resting), "odor_level": 0.0,
                                  "sources": sources, "model_source_sha256": source,
                                  "wall_s": time.perf_counter() - started})
        print(f"Stage B seed {seed} saved", flush=True)


if __name__ == "__main__":
    main()
