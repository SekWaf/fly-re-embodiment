"""Windows serial job runner. No work (including copying) without --experimental.

The operator must verify the GPU is otherwise free and that the v4 study is
complete. This only looks for completion files; never reads held-out scores.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAIN = ROOT.parents[2]
PARENTS = Path("runs/rate-fit/results_v4")
VARIANTS = ("N", "B", "BF")
SEEDS = range(30, 35)


def preflight(execute):
    if Path.cwd() != ROOT:
        raise SystemExit("Run from the astra63 worktree root")
    if (
        "ALL DONE" not in (MAIN / "runs/rate-fit/queue4.log").read_text(errors="replace")
        or not (MAIN / PARENTS / "check4.json").is_file()
    ):
        raise SystemExit("Not ready. Wait for v4 queue AND independent check to finish.")
    for s in SEEDS:
        dst = PARENTS / f"seed{s}.pt"
        src = MAIN / dst
        if not src.is_file():
            raise SystemExit(f"Missing parent {s}")
        if not dst.exists() and execute:
            tmp = dst.with_suffix(".incoming")
            shutil.copyfile(src, tmp)
            tmp.replace(dst)
        if dst.exists() and dst.read_bytes() != src.read_bytes():
            raise SystemExit(f"Changed parent {s}: will not overwrite")
        print(s, hashlib.sha256(src.read_bytes()).hexdigest(), flush=True)


def job(script, *args):
    if (HERE / "STOP").exists():
        raise SystemExit("Stopped between jobs. Remove runs/astra63/STOP to resume.")
    cmd = [sys.executable, "-u", str(HERE / script), *map(str, args)]
    print("Starting", cmd, flush=True)
    subprocess.run(cmd, check=True, creationflags=subprocess.CREATE_NO_WINDOW)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=("fit", "held", "walk"))
    ap.add_argument("variants", nargs="+", choices=VARIANTS)
    ap.add_argument("--experimental", action="store_true")
    args = ap.parse_args()
    if not args.experimental:
        preflight(False)
        print("Read-only preflight. No jobs started.")
        return
    if os.name != "nt":
        raise SystemExit("Windows only")
    import msvcrt

    with (HERE / "queue.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        preflight(True)
        for v in args.variants:
            if args.phase == "fit":
                for s in SEEDS:
                    if not (HERE / v / f"seed{s}.pt").is_file():
                        job("transfer.py", v, s, "--experimental")
            elif args.phase == "held":
                job("held.py", v, "--experimental")
            else:
                if not json.loads((HERE / v / "held.json").read_text())["walk_gate"]:
                    print(v, "failed gate: no walking")
                    continue
                job("walk.py", v, "--experimental")
                job("score.py", v)


if __name__ == "__main__":
    main()
