"""Shared paths, measurements and atomic JSON output for the registered stages."""

import importlib.util
import json
import time
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from statistics import mean, stdev
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results"
ANCHOR_ROOT = HERE.parent / "speed-anchor"
ANCHOR_PATH = ANCHOR_ROOT / "results" / "anchor.json"
ANCHOR_SHA256 = "798065c54d2b626ad22c8a2adddf88d9d914c6b90c46e5ac63334f72d20dfbf8"
PLAN = ROOT / "docs/tracks/speed-anchor-walk-PLAN.md"
LEG_MANIFEST = ROOT / "runs/leg-loop/results/legs_on_active-24204-left/manifest.json"
HUNGRY_MANIFEST = ROOT / "runs/hungry-pilot/active-24001/manifest.json"
HOLD_SEEDS = tuple(range(61045001, 61045009))
SIDES = ("left", "right")
RRN = {"left": "558868", "right": "525015"}
COMMAND = {"DNg100": {"left": "10045", "right": "10056"},
           "DNg97": {"left": "13805", "right": "230783"}}
RRN_SOURCE = "Dallmann et al. (2026), Fig. 4b–e, https://doi.org/10.64898/2026.01.04.697356"
PROVENANCE = "owner-approved anchor (D-FLY-10 A, 2026-12-10)"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")
    with NamedTemporaryFile(dir=path.parent, prefix=".json-", delete=False) as stream:
        pending = Path(stream.name)
        stream.write(payload)
    try:
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def fingerprint(path):
    return {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path.read_bytes()).hexdigest()}


@lru_cache(maxsize=1)
def model_source():
    from fly_reembodiment.recording import environment_metadata

    return environment_metadata()["source"]["tree_sha256"]


@contextmanager
def staggered_start():
    """Keep queue starts 120 s apart even when a prior job exits or the queue resumes."""
    from fly_reembodiment import slots

    with (RESULTS / "slot-start.lock").open("a+b") as lock:
        while not slots._lock(lock):
            time.sleep(1)
        lock.seek(0)
        previous = lock.read(64)
        if previous:
            elapsed = min(120, max(0, time.time() - float(previous)))
            time.sleep(120 - elapsed)
        try:
            yield
        finally:
            lock.seek(0)
            lock.truncate()
            lock.write(f"{time.time():.9f}\n".encode("ascii"))
            lock.flush()


def stats(values):
    values = list(values)
    return {"n": len(values), "mean": mean(values) if values else None,
            "sd": stdev(values) if len(values) >= 2 else None, "values": values}


def sided_positions(brain, table, mask):
    import numpy as np

    positions = {cell: i for i, cell in enumerate(brain.neuron_ids)}
    return {
        side: np.array([positions[cell] for cell in table.index[mask & table.side.eq(side)]],
                       dtype=np.int64)
        for side in SIDES
    }
