#!/usr/bin/env python3
"""Run a batch of commands, at most N at a time, hidden, each with its own log.

The jobs file has one job per line, ``NAME|COMMAND``. Every whole-brain process also takes
a shared brain slot itself (fly_reembodiment.slots), so batches from several helpers never
run more than four brains together; this runner only limits how many of its own jobs wait
at once. Jobs start ``--stagger`` seconds apart (brain setup is memory-heavy).

    uv run --frozen python scripts/run_batch.py jobs.txt runs/my-test/logs --parallel 4
"""

import argparse
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("jobs", type=Path)
    parser.add_argument("logs", type=Path)
    parser.add_argument("--parallel", type=int, default=4)
    parser.add_argument("--stagger", type=float, default=60.0)
    args = parser.parse_args()
    jobs = []
    for line in args.jobs.read_text("utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            name, command = line.split("|", 1)
            jobs.append((name.strip(), command.strip()))
    args.logs.mkdir(parents=True, exist_ok=True)
    running, failed = {}, []
    last_start = 0.0
    while jobs or running:
        for name, proc in list(running.items()):
            if proc.poll() is not None:
                code = proc.returncode
                print(f"{datetime.now():%H:%M:%S} end {name} exit={code}", flush=True)
                if code:
                    failed.append(name)
                del running[name]
        if jobs and len(running) < args.parallel and time.time() - last_start >= args.stagger:
            name, command = jobs.pop(0)
            log = (args.logs / f"{name}.log").open("w", encoding="utf-8")
            running[name] = subprocess.Popen(
                shlex.split(command, posix=True),
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=HIDDEN,
            )
            last_start = time.time()
            print(f"{datetime.now():%H:%M:%S} begin {name}", flush=True)
        time.sleep(2)
    print(f"{datetime.now():%H:%M:%S} all done; failed: {failed or 'none'}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
