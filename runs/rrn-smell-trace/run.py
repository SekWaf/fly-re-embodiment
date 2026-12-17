"""Record held-still Roadrunner trials with one full spike-count vector per trial."""

import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from zipfile import BadZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results"
MANIFEST = ROOT / "runs/hungry-pilot/active-24001/manifest.json"
SEEDS = {1: tuple(range(61043001, 61043017)), 2: tuple(range(61044001, 61044013))}
DOSES = (0, 6)
SMELLS = ("none", "both")
SIDES = ("left", "right")
RECEPTORS = ("ORN_DM1", "ORN_VA2")
ODOR = ("ORN", "ORN_DM1_VA2", *RECEPTORS)
DURATION = 2.0
RRN = {"left": "558868", "right": "525015"}
COMMAND = {
    "DNg100": {"left": "10045", "right": "10056"},
    "DNg97": {"left": "13805", "right": "230783"},
}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value, *, once=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        pending = Path(handle.name)
        handle.write(payload)
    try:
        if once:
            try:
                os.link(pending, path)
            except FileExistsError:
                if path.read_bytes() != payload:
                    raise ValueError(f"cell order or groups changed: {path}")
        else:
            pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def trial_path(results, stage, silence_type, hz, smell, seed):
    return results / f"stage{stage}" / "trials" / silence_type / f"{hz}hz-{smell}-{seed}.json"


def valid_type(kind):
    return isinstance(kind, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", kind) is not None


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_trial(path, stage, silence_type, hz, smell, seed, n_cells, order_hash):
    row = load_json(path)
    expected = {
        "stage": stage,
        "silence_type": silence_type,
        "hz": hz,
        "smell": smell,
        "seed": seed,
        "duration_s": DURATION,
        "odor_level": 0.17 if smell == "both" else 0.0,
        "decoder_span_hz": 25.0,
        "cell_order_sha256": order_hash,
    }
    if any(row[key] != value for key, value in expected.items()):
        raise ValueError("trial metadata does not match its arm or cell order")
    vector_path = path.with_suffix(".npz")
    if sha256(vector_path) != row["spike_vector_sha256"]:
        raise ValueError("spike vector hash does not match trial summary")
    with np.load(vector_path, allow_pickle=False) as data:
        counts = data["counts"]
    if counts.dtype != np.int32 or counts.shape != (n_cells,) or np.any(counts < 0):
        raise ValueError("invalid per-cell spike-count vector")
    return row, counts


def save_trial(path, row, counts):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        pending = Path(handle.name)
    try:
        with pending.open("wb") as handle:
            np.savez_compressed(handle, counts=counts)
        row["spike_vector_sha256"] = sha256(pending)
        pending.replace(path.with_suffix(".npz"))
        write_json(path, row)
    finally:
        pending.unlink(missing_ok=True)


def predecessor():
    spec = importlib.util.spec_from_file_location("rrn_rest", HERE.parent / "rrn-rest/run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def receptor_groups(table):
    masks = (
        table.cell_type.str.startswith("ORN_", na=False),
        table.cell_type.isin(RECEPTORS),
        *(table.cell_type.eq(name) for name in RECEPTORS),
    )
    return {
        name: {side: list(table.index[mask & table.side.eq(side)]) for side in SIDES}
        for name, mask in zip(ODOR, masks, strict=True)
    }


def silence_ids(brain, table, kind):
    if kind == "none":
        return {side: [] for side in (*SIDES, "unknown")}
    # Native type labels are the ones used by the existing type-silencing assay.
    sides_by_id = {cell: row.side for cell, row in table.loc[table.type.eq(kind)].iterrows()}
    provenance = brain.metadata["provenance"]
    for key in ("mirror_missing", "mirror_extra", "mirror_antenna_wind"):
        for entry in provenance.get(key, {}).get("added", []):
            if entry["type"] == kind:
                sides_by_id[entry["new"]] = entry["new_side"]
    by_side = {side: [] for side in (*SIDES, "unknown")}
    for cell in brain.neuron_ids:
        if cell in sides_by_id:
            side = sides_by_id[cell]
            by_side[side if side in SIDES else "unknown"].append(cell)
    if not any(by_side.values()):
        raise ValueError(f"no simulated MaleCNS cells of native type {kind}")
    return by_side


class SpikeCapture:
    """Forward the predecessor's brain calls and capture counts at each step."""

    def __init__(self, brain):
        self.brain = brain
        self.counts = np.zeros(len(brain.neuron_ids), dtype=np.int32)

    def __getattr__(self, name):
        return getattr(self.brain, name)

    def step(self, dt, stimulus):
        self.brain.step(dt, stimulus)
        self.counts += self.brain.last_all_counts


def incomplete_jobs(results, jobs):
    order_path = results / "cells.json"
    if not order_path.is_file():
        return jobs
    order = load_json(order_path)
    size, order_hash = len(order["cell_ids"]), sha256(order_path)
    pending = []
    for job in jobs:
        try:
            read_trial(trial_path(results, *job), *job, size, order_hash)
        except (OSError, KeyError, ValueError, TypeError, BadZipFile):
            pending.append(job)
    return pending


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=int, choices=SEEDS, required=True)
    parser.add_argument("--hz", type=int, choices=DOSES, required=True)
    parser.add_argument("--smell", choices=SMELLS, help="omit to run both smell arms")
    parser.add_argument("--silence-type", default="none")
    parser.add_argument("--check", action="store_true", help="run only seed 211 in scratch results")
    args = parser.parse_args(argv)
    if not valid_type(args.silence_type):
        parser.error("invalid native MaleCNS type name")
    if args.stage == 1 and args.silence_type != "none":
        parser.error("stage 1 is unsilenced")
    if args.check and (args.stage, args.hz, args.smell) != (1, 6, "both"):
        parser.error("the check requires --stage 1 --hz 6 --smell both")
    if os.environ.get("FLY_BRAIN_SLOTS") == "0":
        parser.error("the whole-brain assay requires shared brain slots")

    results = RESULTS / "check-211" if args.check else RESULTS
    jobs = [
        (args.stage, args.silence_type, args.hz, smell, seed)
        for seed in ((211,) if args.check else SEEDS[args.stage])
        for smell in ((args.smell,) if args.smell else SMELLS)
    ]
    jobs = incomplete_jobs(results, jobs)
    if not jobs:
        print("All requested trials already complete", flush=True)
        return

    from fly_reembodiment import slots
    from fly_reembodiment.brain import malecns

    os.chdir(ROOT)
    slots.STAGGER_S = 120
    os.environ["FLY_BRAIN_MAX_CONCURRENT"] = "1" if args.check else "3"
    if sys.platform == "win32":
        import psutil

        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)

    rest = predecessor()
    config = load_json(MANIFEST)["config"]
    config["resting_firing"] = (
        [{"type": "CB0257", "hz": args.hz, "source": rest.SOURCE}] if args.hz else []
    )
    dataset = Path(config["dataset_path"])
    table = malecns.annotations(dataset)
    groups = rest.groups_for(table)
    min_free_gb = 18.0
    if args.check:
        free_gb = slots._free_gb()
        if free_gb < min_free_gb:
            raise RuntimeError(f"check needs {min_free_gb} GiB free, found {free_gb:.2f}")
        print(f"Check startup headroom: {free_gb:.2f} GiB", flush=True)
    slots.acquire_brain_slot("RRN smell trace", min_free_gb=min_free_gb)
    setup_start = time.perf_counter()
    brain, parts, smell_sense = rest.build_assay(config, dataset)
    resting = [part for part in parts.senses if part.name == "resting_firing"]
    for part in resting:
        rest.attach(part, brain, None)
    silenced_by_side = silence_ids(brain, table, args.silence_type)
    silenced = sorted((cell for ids in silenced_by_side.values() for cell in ids), key=int)
    mirrored_missing = bool(silenced) and (
        bool(silenced_by_side["left"]) != bool(silenced_by_side["right"])
    )
    if silenced:
        brain.silence(silenced)
    if set(brain.metadata["silenced_ids"]) != set(silenced):
        raise ValueError("FastBrain reported a different set of silenced cells")
    if mirrored_missing:
        print(f"One-sided type in the simulated graph: {args.silence_type}", flush=True)

    speed = parts.speed
    anchors = COMMAND | {"RRN": RRN}
    if any(
        groups[kind][side] != [cell]
        for kind, pair in anchors.items()
        for side, cell in pair.items()
    ):
        raise ValueError("command or RRN cells differ from the registered assay")
    command = {cell for pair in COMMAND.values() for cell in pair.values()}
    if set(speed.readout_ids) != command or speed.span_hz != 25.0:
        raise ValueError("manifest speed decoder differs from the registered assay")
    positions = {cell: i for i, cell in enumerate(brain.neuron_ids)}
    odor_groups = receptor_groups(table)
    indices = {
        name: {
            side: np.array([positions[cell] for cell in ids], dtype=np.int64)
            for side, ids in sides.items()
        }
        for name, sides in (groups | odor_groups).items()
    }
    indices["command"] = {cell: positions[cell] for cell in speed.readout_ids}
    dynamics = copy.deepcopy(smell_sense.dynamics)
    start = brain.get_state()
    order_path = results / "cells.json"
    write_json(
        order_path, {"cell_ids": list(brain.neuron_ids), "groups": groups | odor_groups}, once=True
    )
    order_hash = sha256(order_path)
    setup_s = time.perf_counter() - setup_start
    print(f"Brain setup and cell order: {setup_s:.2f} s", flush=True)
    for stage, kind, hz, smell, seed in jobs:
        trial_start = time.perf_counter()
        capture = SpikeCapture(brain)
        row = rest.trial(
            capture,
            smell_sense,
            speed,
            start,
            dynamics,
            indices,
            seed=seed,
            arm=smell,
            hz=hz,
            duration=DURATION,
            dt=float(config["coupling_s"]),
        )
        for name in RECEPTORS:
            row["odor_input_spikes"][name] = row["spike_counts"].pop(name)
        row.update(
            {
                "cells": groups,
                "resting_firing": rest.ledger(resting),
                "odor_level": 0.17 if smell == "both" else 0.0,
                "stage": stage,
                "silence_type": kind,
                "silenced_ids": silenced,
                "silenced_ids_by_side": silenced_by_side,
                "mirrored_missing": mirrored_missing,
                "cell_order_sha256": order_hash,
                "trial_wall_s": time.perf_counter() - trial_start,
                "brain_setup_wall_s": setup_s,
            }
        )
        path = trial_path(results, stage, kind, hz, smell, seed)
        save_trial(path, row, capture.counts)
        print(
            f"{path.name} {kind}: {row['trial_wall_s']:.2f} s trial, "
            f"{time.perf_counter() - trial_start:.2f} s including save",
            flush=True,
        )


if __name__ == "__main__":
    main()
