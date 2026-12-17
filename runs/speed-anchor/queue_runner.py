"""Run or explicitly resume the registered queue from Git Bash on Windows."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from uuid import uuid4

from support import HERE, HOLD_SEEDS, PLAN, RESULTS, ROOT, load_json, write_json
from walk import pilot, trials

MARKER = RESULTS / "registration.json"
NAMES = tuple(pilot.trial_name(*key) for key in trials())
PLAN_MARK = b"## SHA-256 pins\n"


def registration():
    body, pins = PLAN.read_bytes().split(PLAN_MARK, maxsplit=1)
    expected = {"Plan body": sha256(body).hexdigest()}
    for path in sorted(HERE.glob("*")):
        if path.suffix in (".py", ".sh") and path.is_file():
            expected[path.relative_to(ROOT).as_posix()] = sha256(path.read_bytes()).hexdigest()
    actual = dict(re.findall(r"^- `?([^`\r\n]+?)`? `([0-9a-f]{64})`$", pins.decode(), re.MULTILINE))
    if actual != expected:
        raise ValueError("Plan or script SHA-256 pins do not match the registered build")
    if len(NAMES) != 48 or len(set(NAMES)) != 48:
        raise ValueError("Stage C must contain exactly 48 distinct trials")
    return expected


def unexpected(directory, allowed):
    if directory.is_dir():
        for path in directory.iterdir():
            if path.name not in allowed and not path.name.startswith(".json-"):
                raise ValueError(f"Unexpected queue output: {path}")


def prepare(resume, pins):
    RESULTS.mkdir(exist_ok=True)
    if resume:
        if load_json(MARKER) != pins:
            raise ValueError("Resume requires the same pinned plan and scripts")
        unexpected(RESULTS, {MARKER.name, "body_curve.json", "hold", "anchor.json", "anchor.sha256",
                             "slot-start.lock", "walk"})
        unexpected(RESULTS / "hold", {f"{seed}.json" for seed in HOLD_SEEDS})
        unexpected(RESULTS / "walk", set(NAMES) | {".attempts", "score.json", "paths.png",
                                                    "median-active.mp4", "visual-review.json"})
    else:
        if any(RESULTS.iterdir()) or (HERE / "anchor.json").exists() or (HERE / "anchor.sha256").exists():
            raise ValueError("First launch requires clean results and anchor paths. Use --resume for this queue.")
        write_json(MARKER, pins)


def trial_complete(path, key, digest):
    row = load_json(path / "complete.json")
    arm, seed, bearing = key
    expected = {"kind": "stage_c", "arm": arm, "seed": seed, "bearing": bearing,
                "simulated_s": 8, "rows": 400, "anchor_sha256": digest,
                "trace_sha256": sha256((path / "trace.jsonl").read_bytes()).hexdigest()}
    if any(row[name] != value for name, value in expected.items()):
        raise ValueError(f"Completed trial does not match its registered identity: {path}")


def stage_c():
    anchor = RESULTS / "anchor.json"
    digest = sha256(anchor.read_bytes()).hexdigest()
    out = RESULTS / "walk"
    attempts = out / ".attempts"
    attempts.mkdir(parents=True, exist_ok=True)
    remaining = []
    for key in trials():
        target = out / pilot.trial_name(*key)
        if target.exists():
            trial_complete(target, key, digest)
        else:
            remaining.append((key, target))
    workers = {}
    failed = False
    try:
        for key, target in remaining:
            while len(workers) >= 3:
                failed |= reap(workers, digest)
                if len(workers) >= 3:
                    time.sleep(1)
            staging = attempts / f"{target.name}-{uuid4().hex}"
            with staging.with_suffix(".log").open("wb") as log:
                child = subprocess.Popen([sys.executable, str(HERE / "walk.py"), "run",
                                          *map(str, key), "--anchor", str(anchor), "--output", str(staging)],
                                         stdout=log, stderr=subprocess.STDOUT)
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


def script(name, *args):
    return subprocess.run([sys.executable, str(HERE / name), *args], cwd=ROOT).returncode


def main():
    from fly_reembodiment import slots

    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--resume", action="store_true")
    action.add_argument("--check", action="store_true", help="verify pins and run no-brain tests only")
    args = parser.parse_args()
    try:
        pins = registration()
        if args.check:
            return script("test_speed_anchor.py")
        if os.environ.get("FLY_BRAIN_SLOTS") == "0":
            raise ValueError("The registered queue requires shared brain slots")
        with (HERE / "queue.lock").open("a+b") as lock:
            if not slots._lock(lock):
                raise ValueError("A speed-anchor queue already owns the results")
            prepare(args.resume, pins)
            for name, options in (("body_curve.py", ()), ("anchor.py", ("--body-only",)),
                                  ("anchor_hold.py", ()), ("anchor.py", ())):
                if code := script(name, *options):
                    print(f"Stopped before Stage C ({name} exit {code}).", flush=True)
                    return code
            failed = stage_c()
            code = script("score.py")
            if not failed and code in (0, 1) and script("visuals.py"):
                return 2
            return 2 if failed else code
    except (OSError, KeyError, ValueError) as error:
        print(f"Queue stopped: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
