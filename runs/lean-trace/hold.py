"""Lean trace held-still arms (docs/tracks/lean-trace-PLAN.md): the Stage 1 harness of
runs/mirror-left-orns/stage1.py, with the antenna wiring arm as the only change."""

import argparse
import copy
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mirror-left-orns"))
from support import ANCHOR_PATH, ROOT, SIDES, load_json, sided_positions, write_json  # noqa: E402
from stage1 import DISCARD, DURATION, ODORS, SEEDS  # noqa: E402

ARMS = {"on": {"malecns_mirror_left_orns": True},
        "swapL": {"malecns_mirror_all_orns": "left"},
        "swapR": {"malecns_mirror_all_orns": "right"}}
OUTPUT = HERE / "results" / "hold"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    from walk import pilot, read_anchor, trial_settings

    from fly_reembodiment import foraging, slots
    from fly_reembodiment.pipeline import StepContext, attach

    pilot.setup_imports()
    from still_fly_smell_sides import reset_trial

    if sys.platform == "win32":
        import psutil

        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    os.environ["FLY_BRAIN_MAX_CONCURRENT"] = "1"
    slots.acquire_brain_slot("lean trace held-still", min_free_gb=18)
    started = time.perf_counter()
    config = trial_settings("active", SEEDS[0], "left", read_anchor(ANCHOR_PATH))
    config["malecns_mirror_left_orns"] = False
    config |= ARMS[args.arm]
    brain, circuit = foraging.make_brain(config, Path(config["dataset_path"]))
    parts = foraging.make_parts(config, Path(config["dataset_path"]), circuit, plume_mode=True)
    smell, = [part for part in parts.senses if part.name == "smell"]
    rest, = [part for part in parts.senses if part.name == "resting_firing"]
    attach(smell, brain, None)
    attach(rest, brain, None)
    table = brain.mirrored_orn_annotations
    audit = load_json(ROOT / "runs/smell-sides/audit.json")
    vinegar = [row["type"] for row in audit["vinegar_types"][:12]]
    pn = table["class"].eq("ALPN") & table.type.str.fullmatch(
        rf"(?:{'|'.join(vinegar)})_(?:adPN|lPN|vPN)", na=False
    )
    masks = {"ORN": table.cell_type.str.startswith("ORN_", na=False) & table.side.isin(SIDES),
             "PN": pn, "DNa02": table.type.eq("DNa02")}
    indices = {group: sided_positions(brain, table, mask) for group, mask in masks.items()}
    if any(not len(group[side]) for group in indices.values() for side in SIDES):
        raise ValueError("requires bilateral ORN, vinegar PN and DNa02 groups")
    output = HERE / "SMOKE" if args.smoke else OUTPUT
    prov = brain.metadata["provenance"]
    write_json(output / f"{args.arm}-groups.json", {
        "vinegar_types": vinegar,
        "groups": {g: {s: len(v[s]) for s in SIDES} for g, v in indices.items()},
        "mirror": {k: prov[k] for k in ("mirror_left_orns", "mirror_all_orns") if k in prov},
    })
    start_state = brain.get_state()
    dynamics = copy.deepcopy(smell.dynamics)
    dt = config["coupling_s"]
    simulated_s, discard = (0.2, 0.0) if args.smoke else (DURATION, DISCARD)
    setup_wall_s = time.perf_counter() - started
    for seed in SEEDS[:1] if args.smoke else SEEDS:
        for odor_arm, odor in ODORS.items():
            t0 = time.perf_counter()
            reset_trial(brain, start_state, smell, dynamics, seed)
            brain.seed_resting_firing(10_000 + seed)
            spikes = {group: dict.fromkeys(SIDES, 0) for group in indices}
            for tick in range(round(simulated_s / dt)):
                brain.step(dt, smell.stimulus(StepContext(tick * dt, dt, None, None, None, odor)))
                if tick >= round(discard / dt):
                    for group, sides in indices.items():
                        for side in SIDES:
                            spikes[group][side] += int(brain.last_all_counts[sides[side]].sum())
            row = {"arm": args.arm, "odor_arm": odor_arm, "seed": seed, "odor": odor,
                   "simulated_s": simulated_s, "discard_s": discard, "spikes": spikes,
                   "wall_s": time.perf_counter() - t0, "setup_wall_s": setup_wall_s}
            write_json(output / f"{args.arm}-{odor_arm}-{seed}.json", row)
            print(f"{args.arm}-{odor_arm}-{seed} {row['wall_s']:.1f} s", flush=True)


if __name__ == "__main__":
    main()
