"""Run the registered held-still smell trials or their separate 200 ms smoke."""

import argparse
import copy
import os
import sys
import time
from pathlib import Path

from support import ANCHOR_PATH, HERE, RESULTS, ROOT, SIDES, load_json, sided_positions, write_json

MIRRORS = ("off", "on")
ODORS = {"left": (0.01, 0.0), "right": (0.0, 0.01), "none": (0.0, 0.0)}
SEEDS = tuple(range(61046001, 61046007))
DURATION = 2.0
DISCARD = 0.5
SMOKE_SEED = 24390
OUTPUT = RESULTS / "hold"


def trial_path(output, mirror, odor, seed):
    return output / f"{mirror}-{odor}-{seed}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mirror", choices=MIRRORS)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    from walk import pilot, read_anchor, trial_settings

    from fly_reembodiment import foraging, slots
    from fly_reembodiment.brain import malecns
    from fly_reembodiment.pipeline import StepContext, attach

    pilot.setup_imports()
    from still_fly_smell_sides import reset_trial

    if os.environ.get("FLY_BRAIN_SLOTS") == "0":
        raise ValueError("Stage 1 requires the shared brain slots")
    if sys.platform == "win32":
        import psutil

        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    os.environ["FLY_BRAIN_MAX_CONCURRENT"] = "1"
    slots.STAGGER_S = 120
    if args.smoke and slots._free_gb() < 18:
        raise RuntimeError("Stage 1 smoke requires at least 18 GiB available")
    slots.acquire_brain_slot("mirror left ORNs held-still", min_free_gb=18)
    started = time.perf_counter()

    anchor = read_anchor(ANCHOR_PATH)
    config = trial_settings("active", SEEDS[0], "left", anchor)
    config["malecns_mirror_left_orns"] = args.mirror == "on"
    dataset = Path(config["dataset_path"])
    brain, circuit = foraging.make_brain(config, dataset)
    parts = foraging.make_parts(config, dataset, circuit, plume_mode=True)
    smell, = [part for part in parts.senses if part.name == "smell"]
    rest, = [part for part in parts.senses if part.name == "resting_firing"]
    attach(smell, brain, None)
    attach(rest, brain, None)

    table = getattr(brain, "mirrored_orn_annotations", None)
    if table is None:
        table = malecns.annotations(dataset)
    audit = load_json(ROOT / "runs/smell-sides/audit.json")
    vinegar = [row["type"] for row in audit["vinegar_types"][:12]]
    if len(set(vinegar)) != 12:
        raise ValueError("Expected 12 distinct vinegar types from the smell-sides audit")
    # A single glomerulus prefix and a single PN suffix identify the uniglomerular types.
    pn = table["class"].eq("ALPN") & table.type.str.fullmatch(
        rf"(?:{'|'.join(vinegar)})_(?:adPN|lPN|vPN)", na=False
    )
    masks = {"ORN": table.cell_type.str.startswith("ORN_", na=False),
             "PN": pn, "DNa02": table.type.eq("DNa02")}
    indices = {group: sided_positions(brain, table, mask) for group, mask in masks.items()}
    if any(not len(group[side]) for group in indices.values() for side in SIDES):
        raise ValueError("Stage 1 requires bilateral ORN, vinegar PN and DNa02 groups")
    output = HERE / "SMOKE" / "hold" if args.smoke else OUTPUT
    groups = {
        group: {side: [brain.neuron_ids[i] for i in sides[side]] for side in SIDES}
        for group, sides in indices.items()
    }
    write_json(output / f"{args.mirror}-groups.json", {"vinegar_types": vinegar, "groups": groups})
    if args.mirror == "on":
        write_json(HERE / "mirror-report.json", brain.metadata["provenance"]["mirror_left_orns"])
    start_state = brain.get_state()
    dynamics = copy.deepcopy(smell.dynamics)
    dt = config["coupling_s"]
    simulated_s, discard = (0.2, 0.0) if args.smoke else (DURATION, DISCARD)
    setup_wall_s = time.perf_counter() - started
    print(f"Stage 1 {args.mirror} setup {setup_wall_s:.2f} wall s", flush=True)
    for seed in (SMOKE_SEED,) if args.smoke else SEEDS:
        for arm, odor in ODORS.items():
            started = time.perf_counter()
            reset_trial(brain, start_state, smell, dynamics, seed)
            brain.seed_resting_firing(10_000 + seed)
            spikes = {group: dict.fromkeys(SIDES, 0) for group in indices}
            for tick in range(round(simulated_s / dt)):
                ctx = StepContext(tick * dt, dt, None, None, None, odor)
                brain.step(dt, smell.stimulus(ctx))
                if tick >= round(discard / dt):
                    for group, sides in indices.items():
                        for side in SIDES:
                            spikes[group][side] += int(brain.last_all_counts[sides[side]].sum())
            elapsed = time.perf_counter() - started
            row = {
                "kind": "SMOKE" if args.smoke else "stage_1", "mirror": args.mirror,
                "odor_arm": arm, "seed": seed, "odor": odor, "simulated_s": simulated_s,
                "discard_s": discard, "spikes": spikes, "wall_s": elapsed,
                "wall_s_per_simulated_s": elapsed / simulated_s, "setup_wall_s": setup_wall_s,
            }
            write_json(trial_path(output, args.mirror, arm, seed), row)
            print(f"{row['kind']} {args.mirror}-{arm}-{seed} {elapsed / simulated_s:.2f} "
                  "wall s per simulated s", flush=True)


if __name__ == "__main__":
    main()
