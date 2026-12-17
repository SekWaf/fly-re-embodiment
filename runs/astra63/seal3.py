"""Isolated four-donor confirmation. Requires fresh fit4 parents. No check4 access."""

import argparse
import hashlib
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

from round2 import faster, recipe
from stages import HERE, MAIN, PARENTS, ROOT, job

DONORS = (35, 36, 37, 38)
BASE = HERE / "seal3"
REPLAY = "active-24210-behind"
PLAN = ROOT / "docs/tracks/astra63-round3-final-PLAN.md"
KEY = "ASTRA63_SEAL3"
ANGLES = (78, -78, 102, -102, 14, -14, 166, -166)
TILT = 10
SEED_BASE = 96300


def sha(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def atomic(path, value):
    tmp = path.with_suffix(".incoming")
    tmp.write_text(json.dumps(value, indent=1, allow_nan=False))
    tmp.replace(path)


def inputs(execute):
    if Path.cwd() != ROOT:
        raise SystemExit("Run from the Astra worktree root")
    files = [
        *HERE.glob("*.py"),
        HERE / "calibration.json",
        PLAN,
        *sorted((ROOT / "src/fly_reembodiment").rglob("*.py")),
        ROOT / "runs/rate-fit/fit4.py",
        ROOT / "runs/rate-fit/governor.py",
        ROOT / "configs/circuits/orn_responses_acv_v783.json",
    ]
    files.extend(
        ROOT / "runs/new-approach" / name
        for name in ["W_left_orns_even.npz", "table_left_orns_even.pkl", "twin_left_orns_even.npy"]
    )
    files.extend(
        MAIN / "runs/speed-anchor/results/walk" / source / "trace.jsonl"
        for source in ["active-24208-ahead", REPLAY]
    )
    src = [MAIN / PARENTS / f"seed{d}.pt" for d in DONORS]
    files.extend(path.with_suffix(".json") for path in src)
    for path in [*src, *files]:
        if not path.is_file():
            raise SystemExit(f"Not ready: missing {path}")
    for d, path in zip(DONORS, src, strict=True):
        training = json.loads(path.with_suffix(".json").read_text())
        if (
            training.get("seed") != d
            or training.get("steps") != 600
            or path.with_suffix(".ckpt").exists()
        ):
            raise SystemExit(f"Wrong seed, step count, or unfinished parent: {path}")
    parent_hashes = [sha(path) for path in src]
    if len(set(parent_hashes)) != 4:
        raise SystemExit("Duplicate parent")
    old = {sha(f) for i in range(30, 35) for f in [MAIN / PARENTS / f"seed{i}.pt"] if f.exists()}
    if old.intersection(parent_hashes):
        raise SystemExit("Reused development checkpoint")
    for path in src:
        dest = ROOT / PARENTS / path.name
        if execute and not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(".incoming")
            shutil.copyfile(path, tmp)
            tmp.replace(dest)
        if dest.exists() and sha(dest) != sha(path):
            raise SystemExit(f"Stale local donor: {dest}")
    return {str(f): sha(f) for f in sorted(files + src)}


def train(d):
    recipe(d)
    parent = faster(d)
    job("polish.py", "a", parent)
    job("joint3.py", "test", f"a{d}")
    job("retention.py", f"test{d}")


def run(phase):
    import msvcrt

    with (HERE / "queue.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        fingerprint = inputs(True)
        manifest = BASE / "manifest.json"
        if manifest.exists():
            meta = json.loads(manifest.read_text())
            if (
                meta["version"] != 3
                or meta["inputs"] != fingerprint
                or meta["donors"] != list(DONORS)
            ):
                raise SystemExit("Wrong experiment or changed files")
            ident = meta["id"]
            if uuid.UUID(hex=ident).hex != ident:
                raise SystemExit("Invalid seal id")
            folder = BASE / ident
            if not folder.is_dir():
                raise SystemExit("Missing sealed working folder")
        else:
            if phase != "fit" or (BASE.exists() and any(BASE.iterdir())):
                raise SystemExit("Require new empty seal3 and fit first")
            ident = uuid.uuid4().hex
            folder = BASE / ident
            folder.mkdir(parents=True, exist_ok=False)
            meta = {
                "version": 3,
                "donors": DONORS,
                "id": ident,
                "inputs": fingerprint,
                "outputs": {},
            }
            shutil.copyfile(HERE / "calibration.json", folder / "calibration.json")
            meta["outputs"]["calibration.json"] = sha(folder / "calibration.json")
            atomic(manifest, meta)
        print("Seal folder", folder, flush=True)
        os.environ[KEY] = ident
        if (folder / "STOP").exists():
            raise SystemExit("Stopped")
        outputs = meta["outputs"]
        for key, value in outputs.items():
            if sha(folder / key) != value:
                raise SystemExit(f"Sealed output changed: {key}")

        def record(*paths):
            for file in paths:
                outputs[file.relative_to(folder).as_posix()] = sha(file)
            atomic(manifest, meta)

        if phase == "fit":
            if "selected.npy" not in outputs:
                job("focus.py")
                record(folder / "selected.npy")
            for d in DONORS:
                if f"test{d}.pt" in outputs:
                    continue
                train(d)
                record(
                    *[folder / f"test{d}{ext}" for ext in [".pt", ".joint.json", ".retain.json"]]
                )
            return
        if not all(f"test{d}.pt" in outputs for d in DONORS):
            raise SystemExit("Incomplete fit")
        if phase == "held":
            if "assay/held.json" in outputs:
                raise SystemExit("Already sealed; read saved results")
            job("seal3.py", "_held")
            assay = folder / "assay"
            record(assay / "held.json", *[assay / f"test{d}.probe.json" for d in DONORS])
            return
        if "assay/held.json" not in outputs:
            raise SystemExit("Require sealed assay and delivery audit")
        if not json.loads((folder / "assay/held.json").read_text())["walk_gate"]:
            raise SystemExit("Gate failed: no walks")
        if "assay/score.json" in outputs:
            raise SystemExit("Already scored")
        job("seal3.py", "_walk")
        record(folder / "assay/score.json", *sorted((folder / "walk").glob("*.json")))


def worker(phase):
    import challenge as c
    from runtime import HERE as folder

    if folder.parent != BASE or folder.name != os.environ[KEY]:
        raise SystemExit("Unexpected output location")
    c.FOLDER = folder / "assay"
    c.PREFIX = "test"
    c.DONORS = DONORS
    c.BEARINGS = (None, 68, -68, 112, -112)
    c.ANGLES = ANGLES
    if phase == "_held":
        c.held(level=0.0825, replay=REPLAY, fixed=0.151, strong=0.66, weak=0.27)
        return
    from parallel3 import Pool, jobs

    result = json.loads((c.FOLDER / "held.json").read_text())
    if not result["walk_gate"]:
        raise SystemExit("Gate failed")
    pool = Pool()
    try:
        for d in DONORS:
            name = f"test{d}"
            if result["hashes"][str(d)] != sha(folder / (name + ".pt")):
                raise SystemExit("Changed weights")
            pool.run(name, folder / "walk", jobs(SEED_BASE + d, ANGLES, 10, 200, TILT))
    finally:
        pool.close()
    c.score(trace_root=folder / "walk", seed_base=SEED_BASE, lateral_angles=(78, 102), tilt=TILT)


if __name__ == "__main__":
    if KEY in os.environ:
        if sys.argv[1:] not in (["_held"], ["_walk"]):
            raise SystemExit("Do not set the seal environment variable")
        worker(sys.argv[1])
    else:
        ap = argparse.ArgumentParser()
        ap.add_argument("phase", choices=("fit", "held", "walk"))
        ap.add_argument("--experimental", action="store_true")
        args = ap.parse_args()
        if args.experimental:
            run(args.phase)
        else:
            print("Read only. Verify GPU availability.", inputs(False))
