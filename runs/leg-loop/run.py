"""Prepare the registered leg-loop trials or run a 0.2 s engineering smoke."""

import argparse
from contextlib import contextmanager
import gc
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import steer_pilot_run as pilot

ARMS = ("legs_on_active", "legs_on_blind", "legs_off_active")
SEEDS = (24204, 24205, 24206, 24207)
BEARINGS = pilot.BEARINGS
SPIKE_COLUMNS = ("hook", "claw", "club", "touch", "DNa02", "AN03A008", "AN04B003")


def trial_settings(arm, seed, bearing):
    return pilot.trial_settings(arm, seed, bearing) | {
        "odor_blind": arm == "legs_on_blind",
        "leg_mechanosensation": arm != "legs_off_active",
    }


def trials():
    return pilot.trials(SEEDS, ARMS)


@contextmanager
def staggered_slot(path):
    """Serialize starts even if the previous worker exits before 120 seconds."""
    from fly_reembodiment import slots

    with path.open("a+b") as gate:
        while not slots._lock(gate):
            time.sleep(1)
        gate.seek(0)
        previous = gate.read(64)
        if previous:
            time.sleep(max(0, 120 - (time.monotonic() - float(previous))))
        try:
            yield
        finally:
            gate.seek(0)
            gate.truncate()
            gate.write(f"{time.monotonic():.9f}\n".encode())
            gate.flush()


def smoke(output):
    arm, seed, bearing = ARMS[0], SEEDS[0], "left"
    base = pilot.trial_settings(arm, seed, bearing) | {"max_duration_s": 0.2}
    traces = {}
    output.mkdir()
    for mode, overrides in (("absent", {}), ("off", {"leg_mechanosensation": False}),
                            ("on", {"leg_mechanosensation": True})):
        print(f"Smoke {mode}", flush=True)
        folder = output / mode
        pilot.run_trial(arm, seed, bearing, folder, config=base | overrides,
                        max_concurrent=4, min_free_gb=18, log_leg_spikes=mode == "on")
        traces[mode] = (folder / "trace.jsonl").read_bytes()
        assert len(traces[mode].splitlines()) == 10
        gc.collect()
    if traces["absent"] != traces["off"]:
        raise ValueError("Absent and explicit-off traces differ")
    rows = [json.loads(line) for line in traces["on"].splitlines()]
    report = {
        "seed": seed, "bearing": bearing, "duration_s": 0.2, "rows": len(rows),
        "absent_equals_off": True,
        "absent_off_sha256": hashlib.sha256(traces["off"]).hexdigest(),
        "absent_off_bytes": len(traces["off"]),
        "on_spikes_left_right": {
            name: [sum(row["leg_spikes"][name][i] for row in rows) for i in range(2)]
            for name in SPIKE_COLUMNS
        },
    }
    (output / "comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    run = actions.add_parser("run")
    run.add_argument("arm", choices=ARMS)
    run.add_argument("seed", type=int, choices=SEEDS)
    run.add_argument("bearing", choices=BEARINGS)
    run.add_argument("--output", type=Path, required=True)
    short = actions.add_parser("smoke")
    short.add_argument("--output", type=Path, required=True)
    off_smoke = actions.add_parser("off-smoke")
    off_smoke.add_argument("--output", type=Path, required=True)
    off_smoke.add_argument("--pre-change", action="store_true", help="use with the committed baseline source")
    args = parser.parse_args()
    if args.action == "list":
        for trial in trials():
            print(*trial)
    elif args.action == "smoke":
        smoke(args.output.resolve())
    else:
        output = args.output.resolve()
        short_off = args.action == "off-smoke"
        arm, seed, bearing = (ARMS[-1], SEEDS[0], "left") if short_off else (args.arm, args.seed, args.bearing)
        config = trial_settings(arm, seed, bearing)
        if short_off:
            config["max_duration_s"] = 0.2
        pilot.run_trial(arm, seed, bearing, output, config=config, max_concurrent=4,
                        min_free_gb=18 if short_off else 16,
                        log_leg_spikes=not (short_off and args.pre_change),
                        slot_gate=staggered_slot(output.parent / "slot-start.lock"))


if __name__ == "__main__":
    main()
