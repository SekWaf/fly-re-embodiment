#!/usr/bin/env python3
"""Looming escape through FlyVis: does the giant fiber (DNp01) fire for looming only?

One process = one condition (runs/vision/PLAN.md): ``original`` brain, ``shuffled`` wiring, or
``silenced`` (all LPLC2 and LC4 neurons silenced). Per seed, three trials from the same rested
brain: loom, static disk, receding disk (fly_reembodiment.vision_stimuli.looming_set), each
as 15 grey steps, 25 stimulus steps and 5 grey steps of 20 ms. Both eyes see the same frames
through FlyVisSense: FlyVis (a hidden worker in .venv-flyvis) turns them into rates of the
FlyWire optic-lobe neurons it covers, and the spiking brain carries the rest.

    PYTHONPATH=src .venv/Scripts/python.exe scripts/vision_loom_test.py --condition original \
        --seeds 700 701 702 703 704 705 706 707 --output runs/vision/original
"""

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
FLYVIS_ROOT = Path("C:/My Projects (AW)/fly-re-embodiment/data/raw/flyvis")
PRE, STIM, POST = 15, 25, 5
DEFAULT_SEEDS = list(range(700, 708))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--condition", choices=["original", "shuffled", "silenced"], required=True)
    parser.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    parser.add_argument("--stimuli", nargs="+", default=["loom", "static", "recede"])
    parser.add_argument("--types", nargs="+", default=None, help="limit driven FlyVis cell types")
    parser.add_argument("--tonic", type=float, default=None, help="exploratory: override tonic Hz")
    parser.add_argument("--per-node-rest", action="store_true", help="v2 rate map")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    import flygym

    from fly_reembodiment.brain import antennal_lobe as al
    from fly_reembodiment.brain.fast import FastBrain
    from fly_reembodiment.pipeline import StepContext
    from fly_reembodiment.vision_flyvis import (
        ColumnMap,
        FlyVisClient,
        FlyVisSense,
        RateMap,
        ommatidia_uv,
    )
    from fly_reembodiment.vision_stimuli import GREY, looming_set, site_degrees

    id_map = np.load(
        Path(flygym.__file__).parent / "assets/model/neuromechfly/vision/ommatidia_id_map.npy"
    )
    omm_uv = ommatidia_uv(id_map)
    xy = site_degrees(omm_uv[:, 0], omm_uv[:, 1])
    stimuli = looming_set(xy)
    grey = np.full(721, GREY)

    table = al.load_annotations(DATASET)
    ct = table.cell_type.fillna("")
    groups = {}
    for ty in ("DNp01", "LPLC2", "LC4"):
        for side, s in (("left", "L"), ("right", "R")):
            groups[f"{ty}_{s}"] = list(table.index[(ct == ty) & (table.side == side)])
    columns = ColumnMap.load(ROOT / "configs/circuits/flyvis_columns_v783.json")
    rates = RateMap.load(ROOT / "configs/circuits/flyvis_gains_v783.json")
    if args.tonic is not None:
        rates.tonic_hz = args.tonic
    for ty, c in columns.cells.items():
        groups[f"fv_{ty}"] = list(c["ids"])

    shuffled = 1 if args.condition == "shuffled" else None
    gf = groups["DNp01_L"] + groups["DNp01_R"]
    brain = FastBrain(DATASET, gf, seed=args.seeds[0], shuffled_seed=shuffled)
    pos = {x: i for i, x in enumerate(brain.neuron_ids)}
    members = {g: np.array([pos[i] for i in ids if i in pos]) for g, ids in groups.items()}
    names = list(groups)

    client = FlyVisClient(root_dir=FLYVIS_ROOT, log=args.output.with_suffix(".worker.log"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    client.start()
    sense = FlyVisSense(
        client, columns, rates, omm_uv, types=args.types, per_node_rest=args.per_node_rest
    )
    body = type("Body", (), {})()
    ctx = StepContext(0.0, 0.02, None, body, None)
    silence_ids = groups["LPLC2_L"] + groups["LPLC2_R"] + groups["LC4_L"] + groups["LC4_R"]

    def readouts(frame):
        out = np.zeros((2, 721, 2))
        out[:, :, 0] = frame
        return out

    trials, counts, driven = [], [], []
    for seed in args.seeds:
        for stim in args.stimuli:
            t0 = time.perf_counter()
            brain.reset(seed=seed)
            if args.condition == "silenced":
                brain.silence(silence_ids)
            sense.reset()
            frames = [grey] * PRE + list(stimuli[stim]) + [grey] * POST
            per_step, hz = [], []
            for frame in frames:
                body.ommatidia = lambda f=frame: readouts(f)
                drive = sense.stimulus(ctx)
                brain.step(0.02, drive)
                c = brain.last_all_counts
                per_step.append([int(c[members[g]].sum()) for g in names])
                hz.append(sense.row()["flyvis_mean_rate_hz"])
            counts.append(per_step)
            trials.append({"seed": seed, "stimulus": stim})
            driven.append(sense.last.get("flyvis_driven"))
            gfc = sum(
                sum(s[names.index(g)] for s in per_step[PRE:]) for g in ("DNp01_L", "DNp01_R")
            )
            print(
                f"{args.condition} seed {seed} {stim}: GF spikes after onset {gfc}, "
                f"driven {driven[-1]}, {time.perf_counter() - t0:.0f} s",
                flush=True,
            )
    client.close()
    args.output.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.output / "counts.npz", counts=np.array(counts, dtype=np.int32))
    report = {
        "condition": args.condition,
        "steps": {"pre": PRE, "stim": STIM, "post": POST, "step_s": 0.02},
        "groups": names,
        "group_sizes": {g: len(m) for g, m in members.items()},
        "trials": trials,
        "driven_neurons_last_step": driven,
        "types_driven": args.types or "all mapped",
        "brain_metadata": {
            k: brain.metadata.get(k) for k in ("seed", "shuffled_seed", "silenced_ids")
        }
        | {"silenced": len(brain.metadata.get("silenced_ids", []))},
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=1, default=str), "utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
