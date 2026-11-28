#!/usr/bin/env python3
"""Check that a change to the food loop leaves runs exactly as they were.

Runs a few short scenes that pass through every part of the loop (smell with resting
firing, plume, dust and grooming, mouth and foot taste, eating two foods, sight, the
hand-made baseline and the wind model) and saves their traces. Run it once before a
refactor (``--write before``) and once after (``--write after``), then
``--compare before after``: every trace row and metric must match except wall-clock times.

    uv run --frozen python scripts/loop_parity.py --write runs/loop-parity/before
"""

import argparse
import json
import sys
import tomllib
from pathlib import Path

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
WALL = {"setup_wall_s", "loop_wall_s", "real_time_factor"}
# Empty fields the old loop wrote for senses that were off (eye_light without eyes).
PLACEHOLDERS = ([[], []],)


def base() -> dict:
    config = tomllib.loads(Path("configs/food_brain.toml").read_text(encoding="utf-8"))
    config.update(
        engine="fast",
        seed=7,
        video=False,
        max_duration_s=1.2,
        # Two foods close to the start so eating, the second food and taste all happen.
        foods_mm=[[2.9, 0.3], [5.5, 1.5]],
        eat_s=0.2,
    )
    return config


def brain_full() -> dict:
    c = base()
    c.update(
        brain_balance=True,
        ipsi_boost=1.4,
        antennal_lobe="cut",
        receptor_factor=0.16,
        circuit="configs/circuits/olfactory_vinegar6_v783.json",
        drop_one_sided=True,
        navigation="plume",
        dn_drive_hz=400.0,
        encoder="hill",
        encoder_hill=0.2,
        steer_scale_hz=20.0,
        steer_tau_s=0.3,
        senses=["smell", "taste"],
        orn_spontaneous_hz=8.0,
        leg_taste="configs/circuits/leg_taste_v783.json",
        dust_times_s=[0.3],
        groom_circuit="configs/circuits/dust_jo_ce_both_v783.json",
        dust_encoding="constant",
    )
    return c


def brain_sight() -> dict:
    c = brain_full()
    c.update(
        senses=["smell", "vision", "taste"],
        eye_map="configs/circuits/eye_map_v783.json",
        eye_encoder="lamina",
        dust_times_s=[],
        orn_spontaneous_hz=0.0,
        max_duration_s=0.6,
    )
    return c


def handmade() -> dict:
    c = tomllib.loads(Path("configs/food.toml").read_text(encoding="utf-8"))
    c.update(seed=7, video=False, max_duration_s=1.2, foods_mm=[[2.9, 0.3], [5.5, 1.5]])
    return c


def brain_wind() -> dict:
    c = brain_full()
    c.update(navigation="wind", wind_base_drive=1.0, wind_sense_hz=100.0, max_duration_s=0.8)
    return c


SCENES = {
    "brain_full": brain_full,
    "brain_sight": brain_sight,
    "handmade": handmade,
    "brain_wind": brain_wind,
}


def write(folder: Path, names) -> None:
    from fly_reembodiment import foraging

    groom = tomllib.loads(Path("configs/grooming.toml").read_text(encoding="utf-8"))
    for name in names:
        config = SCENES[name]()
        if config.get("dust_times_s"):  # as scripts/watch_fly.py --dust sets them
            config.update(
                groom_decoder_ids=groom["decoder_ids"],
                groom_rate_hz=groom["rate_hz"],
                groom_threshold_hz=groom["decoder_threshold_hz"],
                groom_scale_hz=groom["decoder_scale_hz"],
                groom_tau_s=groom["decoder_tau_s"],
            )
        out = folder / name
        folder.mkdir(parents=True, exist_ok=True)
        metrics = foraging.run_food_seeking(config, out, DATASET)
        print(name, metrics["foods_found"], "foods", flush=True)


def resume_check(folder: Path) -> int:
    """Run brain_full in two halves through a save point; the trace must equal the
    uninterrupted run in ``folder/brain_full``."""
    from fly_reembodiment import foraging

    groom = tomllib.loads(Path("configs/grooming.toml").read_text(encoding="utf-8"))
    config = brain_full() | {
        "groom_decoder_ids": groom["decoder_ids"],
        "groom_rate_hz": groom["rate_hz"],
        "groom_threshold_hz": groom["decoder_threshold_hz"],
        "groom_scale_hz": groom["decoder_scale_hz"],
        "groom_tau_s": groom["decoder_tau_s"],
    }
    half = folder / "resume-first-half"
    save = folder / "resume.pkl"
    foraging.run_food_seeking(
        config | {"max_duration_s": 0.5, "checkpoint_path": str(save)}, half, DATASET
    )
    foraging.run_food_seeking(config | {"resume_from": str(save)}, folder / "resumed", DATASET)
    whole = [json.loads(x) for x in (folder / "brain_full" / "trace.jsonl").open()]
    parts = [json.loads(x) for x in (folder / "resumed" / "trace.jsonl").open()]
    same = len(whole) == len(parts) and all(a == b for a, b in zip(whole, parts, strict=True))
    print("resume", "SAME" if same else "DIFFERENT", len(whole), len(parts))
    return 0 if same else 1


def compare(a: Path, b: Path) -> int:
    bad = 0
    for scene in sorted(p.name for p in a.iterdir() if p.is_dir() and p.name in SCENES):
        ra = (a / scene / "trace.jsonl").read_text("utf-8").splitlines()
        rb = (b / scene / "trace.jsonl").read_text("utf-8").splitlines()
        rows_a = [json.loads(x) for x in ra]
        rows_b = [json.loads(x) for x in rb]
        diffs = []
        if len(rows_a) != len(rows_b):
            diffs.append(f"rows {len(rows_a)} vs {len(rows_b)}")
        for i, (x, y) in enumerate(zip(rows_a, rows_b, strict=False)):
            keys = set(x) & set(y)
            for k in sorted(keys):
                if x[k] != y[k]:
                    diffs.append(f"row {i} {k}")
            missing = {k for k in set(x) - set(y) if x[k] not in PLACEHOLDERS}
            if missing:
                diffs.append(f"row {i} missing after: {sorted(missing)}")
            if diffs:
                break
        ma = json.loads((a / scene / "metrics.json").read_text("utf-8"))
        mb = json.loads((b / scene / "metrics.json").read_text("utf-8"))
        for k in sorted(set(ma) | set(mb)):
            if k not in WALL and ma.get(k) != mb.get(k):
                diffs.append(f"metric {k}")
        added = sorted(set(rows_b[0]) - set(rows_a[0])) if rows_a and rows_b else []
        print(scene, "SAME" if not diffs else f"DIFFERENT: {diffs[:5]}", f"(new fields: {added})")
        bad += bool(diffs)
    return bad


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", type=Path)
    parser.add_argument("--scenes", nargs="+", default=list(SCENES))
    parser.add_argument("--compare", type=Path, nargs=2)
    parser.add_argument("--resume", type=Path, help="folder with brain_full: check a save point")
    args = parser.parse_args()
    if args.write:
        write(args.write, args.scenes)
    if args.resume:
        return resume_check(args.resume)
    if args.compare:
        return 1 if compare(*args.compare) else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
