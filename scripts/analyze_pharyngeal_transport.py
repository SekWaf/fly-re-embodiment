"""Replay recorded pharyngeal motor activity through a reduced liquid chamber."""

import argparse
import json
import math
from pathlib import Path

from fly_reembodiment.pharynx import CibarialPump


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def replay(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["config"].get("tastant", "sugar") not in {"sugar", "both"}:
        raise ValueError("This replay requires a sugar trial with recorded mouth contact")
    trace = read_rows(folder / "trace.jsonl")
    motors = read_rows(folder / "pump-inputs.jsonl")
    if not trace or len(trace) != len(motors):
        raise ValueError("Each contact sample requires its recorded motor sample")

    concurrent, fill_first, empty_first = CibarialPump(), CibarialPump(), CibarialPump()
    wet_fill_time = 0.0
    wet_samples = simultaneous_samples = 0
    for observation, record in zip(trace, motors, strict=True):
        if not math.isclose(
            observation["input_time_s"], record["input_time_s"], rel_tol=0, abs_tol=1e-9
        ):
            raise ValueError("Contact and motor samples have different times")
        groups = record["groups"]
        dt = record["duration_s"]
        wet = observation["labellum_on_food"]
        fill = bool(sum(groups["MN12D"]["spikes"]))
        empty = bool(sum(groups["MN11D"]["spikes"]) + sum(groups["MN11V"]["spikes"]))
        wet_samples += wet
        simultaneous_samples += fill and empty
        if wet and fill:
            wet_fill_time += dt
        concurrent.advance(dt, fill_effort=fill, empty_effort=empty, mouth_wet=wet)
        if fill and empty:
            # Counts alone cannot distinguish sub-bin order. Compare both half-bin orderings.
            for pump, order in (
                (fill_first, ((1, 0), (0, 1))),
                (empty_first, ((0, 1), (1, 0))),
            ):
                for fill_command, empty_command in order:
                    pump.advance(
                        dt / 2, fill_effort=fill_command, empty_effort=empty_command, mouth_wet=wet
                    )
        else:
            for pump in (fill_first, empty_first):
                pump.advance(dt, fill_effort=fill, empty_effort=empty, mouth_wet=wet)

    return {
        "samples": len(trace),
        "wet_samples": wet_samples,
        "samples_with_both_motor_groups": simultaneous_samples,
        "wet_fill_bin_expansion_capacity": wet_fill_time / concurrent.fill_time_s,
        "swallowed_chambers": {
            "concurrent": concurrent.swallowed,
            "fill_first": fill_first.swallowed,
            "empty_first": empty_first.swallowed,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    args = parser.parse_args()
    for folder in args.folders:
        print(json.dumps({"trial": folder.name, **replay(folder)}))


if __name__ == "__main__":
    main()
