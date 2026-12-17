"""One serial confirmation queue. No v4 check or score access, ever.

Wait until the original study has concluded and the GPU is free. Do not
start a second worker. No work without explicit confirmation.
"""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from stages import HERE, MAIN, PARENTS, ROOT, job

DONORS = (31, 32, 33, 34)
OUT = HERE / "confirmation"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs(execute):
    if Path.cwd() != ROOT:
        raise SystemExit("Run from worktree root")
    hashes = {}
    for d in DONORS:
        rel = PARENTS / f"seed{d}.pt"
        src = MAIN / rel
        hashes[str(d)] = digest(src)
        if execute and not rel.exists():
            rel.parent.mkdir(parents=True, exist_ok=True)
            tmp = rel.with_suffix(".incoming")
            shutil.copyfile(src, tmp)
            tmp.replace(rel)
        if rel.exists() and digest(rel) != hashes[str(d)]:
            raise SystemExit(f"Changed donor {d}")
    files = [
        HERE / (n + ".py")
        for n in (
            "round2",
            "challenge",
            "condition",
            "cache",
            "rapid",
            "rolling",
            "retention",
            "repair",
            "focus",
            "probe",
            "runtime",
            "fleet",
            "walk",
            "held",
            "score",
            "transfer",
        )
    ]
    files += [
        HERE / "calibration.json",
        ROOT / "src/fly_reembodiment/rate_loop.py",
        ROOT / "src/fly_reembodiment/brain/ratemodel.py",
        ROOT / "runs/rate-fit/fit4.py",
    ]
    files += [
        MAIN / f"runs/speed-anchor/results/walk/{key}/trace.jsonl"
        for key in ("active-24208-ahead", "active-24209-left")
    ]
    hashes.update({str(p): digest(p) for p in files})
    return hashes


def recipe(d):
    base = f"cond{d}"
    one = f"narrow{d}"
    two = f"wide{d}"
    three = f"memory{d}"
    final = f"final{d}"
    job("condition.py", d, base)
    job("cache.py", base)
    job(
        "rolling.py",
        one,
        "--parent",
        base,
        "--start",
        base,
        "--lr",
        0.018,
        "--inner",
        12,
        "--steps",
        36,
        "--guard",
        "--rounds",
        48,
    )
    job(
        "rolling.py",
        two,
        "--parent",
        base,
        "--start",
        one,
        "--lr",
        0.008,
        "--inner",
        8,
        "--steps",
        48,
        "--guard",
        "--wide",
        "--rounds",
        46,
    )
    job("repair.py", two, three)
    job("repair.py", "align", three, final)
    job("retention.py", final)
    return final


def faster(d):
    # R11: continue from the mean-response fit, no second relay initialization.
    parent = f"final{d}"
    name = f"fast{d}"
    job("cache.py", parent, "wide")
    job(
        "rolling.py",
        name,
        "--parent",
        parent,
        "--start",
        parent,
        "--lr",
        0.006,
        "--inner",
        8,
        "--steps",
        48,
        "--guard",
        "--wide",
        "--rounds",
        55,
        "--turn-scale",
        2.3333333,
        "--continue-fit",
        "--perturb",
    )
    job("retention.py", name)
    return name


def run(stage, include_fast):
    import msvcrt

    with (HERE / "queue.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        hashes = inputs(True)
        hashes["secondary_r11"] = include_fast
        OUT.mkdir(exist_ok=True)
        path = OUT / "manifest.json"
        if path.exists():
            saved = json.loads(path.read_text())
            if saved["inputs"] != hashes:
                raise SystemExit("Inputs changed; stop and review")
        elif stage == "fit":
            saved = {"inputs": hashes, "outputs": {}}
        else:
            raise SystemExit("Run fit first")
        for name, value in saved["outputs"].items():
            if digest(HERE / name) != value:
                raise SystemExit(f"Output changed: {name}")

        def save():
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(saved, indent=1))
            tmp.replace(path)

        if stage == "fit" and "selected.npy" not in saved["outputs"]:
            job("focus.py")
            saved["outputs"]["selected.npy"] = digest(HERE / "selected.npy")
            save()
        candidates = [("final", recipe, OUT, [])]
        if include_fast:
            candidates.append(("fast", faster, OUT / "fast", ["--fast"]))
        for prefix, fit, folder, flags in candidates:
            if stage == "fit":
                for d in DONORS:
                    if f"{prefix}{d}.pt" in saved["outputs"]:
                        continue
                    name = fit(d)
                    for ext in (".pt", ".retain.json"):
                        saved["outputs"][name + ext] = digest(HERE / (name + ext))
                    save()
                continue
            if not all(f"{prefix}{d}.pt" in saved["outputs"] for d in DONORS):
                raise SystemExit("Incomplete fit")
        if stage == "fit":
            return
        for prefix, _, folder, flags in candidates:
            result = folder / "held.json"
            key = result.relative_to(HERE).as_posix()
            if stage == "held":
                job("challenge.py", "held", *flags)
                saved["outputs"][key] = digest(result)
                save()
            elif stage == "walk":
                if key not in saved["outputs"]:
                    raise SystemExit("Need held audit and independent review first")
                if not json.loads(result.read_text())["walk_gate"]:
                    print(prefix, "failed gate; skipping walking", flush=True)
                    continue
                job("challenge.py", "walk", *flags)
                job("challenge.py", "score", *flags)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["fit", "held", "walk"])
    ap.add_argument("--experimental", action="store_true")
    ap.add_argument("--include-r11", action="store_true")
    args = ap.parse_args()
    if args.experimental:
        run(args.phase, args.include_r11)
    else:
        print(
            "Read-only preflight. Verify v4 complete, approval, independent review, GPU availability.",
            inputs(False),
        )
