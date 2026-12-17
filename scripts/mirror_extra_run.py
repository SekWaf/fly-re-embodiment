"""Run one condition of the existing held-still assay, with decoded yaw saved."""

import argparse
import json
import os
from pathlib import Path

MANIFEST = Path("runs/hungry-pilot/active-24001/manifest.json")
LEVELS = (0.17, 0.044)
SEEDS = tuple(range(129, 145))
ARMS = ("none", "left", "right", "both")
SOURCE_IDS = {"AN05B007": "12976", "AVLP030": "12561"}
# Only types with a missing verdict in the static audit may enter this tuple.
ELIGIBLE = ("AN05B007", "AVLP030")


def set_priority():
    import ctypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    kernel.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000):  # BELOW_NORMAL_PRIORITY_CLASS
        raise ctypes.WinError(ctypes.get_last_error())


class YawRecorder:
    """Forward the assay brain API while sampling its measured steering readout."""

    def __init__(self, brain, steering, context):
        self.brain = brain
        self.steering = steering
        self.context = context
        self.trials = []

    def __getattr__(self, name):
        return getattr(self.brain, name)

    def set_state(self, state):
        self.brain.set_state(state)
        self.steering.reset()
        self.trials.append([])

    def step(self, dt, stimulus):
        rates = self.brain.step(dt, stimulus)
        yaw = self.trials[-1]
        ctx = self.context(len(yaw) * dt, dt, False, self.brain.last_spike_counts)
        self.steering.read(rates, ctx)
        yaw.append(float(self.steering.filtered))
        return rates


def run(args):
    set_priority()
    import numpy as np
    import still_fly_smell_sides as assay

    from fly_reembodiment import slots
    from fly_reembodiment.motor import MeasuredSteeringReadout
    from fly_reembodiment.pipeline import ReadoutContext

    slots.STAGGER_S = 120.0
    build = assay.build_assay
    recorder = None
    added = None
    expected = ELIGIBLE if args.condition == "on" else ()

    def build_with_readout(config, dataset):
        nonlocal recorder, added
        brain, parts, smell = build(config, dataset)
        added = brain.metadata["provenance"].get("mirror_extra", {}).get("added", [])
        if sorted(item["type"] for item in added) != sorted(expected):
            raise ValueError(f"expected extra mirrors {expected}, got {added}")
        if not isinstance(parts.steering, MeasuredSteeringReadout):
            raise TypeError("manifest must use the measured steering readout")
        recorder = YawRecorder(brain, parts.steering, ReadoutContext)
        return recorder, parts, smell

    args.output.mkdir(parents=True, exist_ok=False)
    assay.build_assay = build_with_readout
    try:
        status = assay.main([
            "--manifest", str(MANIFEST), "--output", str(args.output), "--save-all",
            "--levels", *map(str, LEVELS), "--seeds", *map(str, SEEDS), "--arms", *ARMS,
            "--set", "malecns_mirror_extra=" + json.dumps(list(expected)),
        ])
    finally:
        assay.build_assay = build
    if status:
        return status

    trials = recorder.trials
    if len(trials) != len(LEVELS) * len(SEEDS) * len(ARMS) + 1 or not np.isfinite(trials).all():
        raise ValueError("missing or invalid decoded yaw trials")
    replicate_yaw = trials[0] == trials[-1]
    sidecar = {
        "condition": args.condition,
        "added": added,
        "replicate_yaw_identical": replicate_yaw,
        "yaw_request_deg_s": [float(np.mean(trial)) for trial in trials[:-1]],
    }
    (args.output / "diagnostic.json").write_text(json.dumps(sidecar, indent=2), encoding="utf-8")
    print("replicate yaw identical:", replicate_yaw, flush=True)
    return 0 if replicate_yaw else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="print the schedule without a brain")
    parser.add_argument("--condition", choices=("off", "on"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.check:
        print(f"Eligible mirrors: {', '.join(ELIGIBLE) or 'none'}")
        print(f"Schedule: {LEVELS}, off/on, {len(SEEDS)} paired seeds, {', '.join(ARMS)}")
        print("Shared slots, two workers, 120 s stagger, BelowNormal, no brain started")
        return 0
    if not args.condition or args.output is None:
        parser.error("--condition and --output are required")
    if not ELIGIBLE:
        parser.exit(2, "No candidate passed anatomical eligibility. No brain started.\n")
    if os.environ.get("FLY_BRAIN_SLOTS") == "0":
        parser.exit(2, "This diagnostic requires shared brain slots.\n")
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
