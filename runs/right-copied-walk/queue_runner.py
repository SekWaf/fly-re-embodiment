"""Run only the registered speed-anchor Stage C trials with both antennae right-copied."""

import subprocess
import sys
import time
from hashlib import sha256
from uuid import uuid4

from support import ANCHOR_PATH, HERE, RESULTS, load_json
from walk import pilot, read_anchor, require_equivalence, trials


def trial_complete(path, key, digest):
    row = load_json(path / "complete.json")
    arm, seed, bearing = key
    expected = {"kind": "stage_c", "arm": arm, "seed": seed, "bearing": bearing,
                "simulated_s": 8, "rows": 400, "anchor_sha256": digest,
                "trace_sha256": sha256((path / "trace.jsonl").read_bytes()).hexdigest()}
    if any(row[name] != value for name, value in expected.items()):
        raise ValueError(f"Completed trial does not match its registered identity: {path}")
    if load_json(path / "manifest.json")["config"].get("malecns_mirror_all_orns") != "left":
        raise ValueError(f"Expected a right-copied trial: {path}")


def stage_c():
    require_equivalence()
    read_anchor(ANCHOR_PATH)
    digest = sha256(ANCHOR_PATH.read_bytes()).hexdigest()
    out = RESULTS / "walk"
    attempts = out / ".attempts"
    attempts.mkdir(parents=True, exist_ok=True)
    keys = tuple(trials())
    if len(keys) != 48 or len(set(keys)) != 48:
        raise ValueError("Stage C requires exactly 48 distinct trials")
    remaining = []
    for key in keys:
        target = out / pilot.trial_name(*key)
        if target.exists():
            trial_complete(target, key, digest)
        else:
            remaining.append((key, target))
    workers = {}
    failed = False
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        for key, target in remaining:
            while len(workers) >= 3:
                failed |= reap(workers, digest)
                if len(workers) >= 3:
                    time.sleep(1)
            staging = attempts / f"{target.name}-{uuid4().hex}"
            with staging.with_suffix(".log").open("wb") as log:
                child = subprocess.Popen([sys.executable, str(HERE / "walk.py"), "run",
                                          *map(str, key), "--output", str(staging)],
                                         stdin=subprocess.DEVNULL, stdout=log,
                                         stderr=subprocess.STDOUT, creationflags=creationflags)
            workers[child] = (key, target, staging)
        while workers:
            failed |= reap(workers, digest)
            if workers:
                time.sleep(1)
    finally:
        for child in workers:
            child.terminate()
        for child in workers:
            child.wait()
    return failed


def reap(workers, digest):
    failed = False
    for child, (key, target, staging) in list(workers.items()):
        code = child.poll()
        if code is None:
            continue
        del workers[child]
        if code == 0:
            trial_complete(staging, key, digest)
            staging.rename(target)
        else:
            print(f"Worker failed ({code}): {staging.with_suffix('.log')}", file=sys.stderr, flush=True)
            failed = True
    return failed


if __name__ == "__main__":
    raise SystemExit(int(stage_c()))
