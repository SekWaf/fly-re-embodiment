"""Replay recorded pharyngeal motor activity through a reduced liquid chamber."""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path

from fly_reembodiment.pharynx import CibarialPump


EMPTY_MOTORS = ("MN11V", "MN11D")
DORSAL_FILL_MOTORS = ("MN12D",)
PUBLISHED_LEADING_MOTOR = "MN12V_published"


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def spike_timing(trace, motors, fill_motors=DORSAL_FILL_MOTORS):
    """Measure motor order where consecutive samples both record physical mouth contact."""
    motor_types = (*fill_motors, *EMPTY_MOTORS)
    if not any("spike_offsets_ms" in step["groups"]["MN12D"] for step in motors):
        return None
    totals = dict.fromkeys(motor_types, 0)
    wet_totals = dict.fromkeys(motor_types, 0)
    delays = dict.fromkeys(EMPTY_MOTORS)
    previous_wet = False
    last_fill = None
    for row, step in zip(trace, motors, strict=True):
        wet = previous_wet and row["labellum_on_food"]
        previous_wet = row["labellum_on_food"]
        events = []
        for kind in motor_types:
            group = step["groups"][kind]
            for count, offsets in zip(group["spikes"], group["spike_offsets_ms"], strict=True):
                if len(offsets) != count or any(
                    not 0 <= offset < step["duration_s"] * 1000 for offset in offsets
                ) or any(right <= left for left, right in pairwise(offsets)):
                    raise ValueError("Spike times do not match the recorded window")
                totals[kind] += count
                if wet:
                    wet_totals[kind] += count
                    events.extend((step["input_time_s"] * 1000 + offset, kind) for offset in offsets)
        if not wet:
            last_fill = None
        for time_ms, kind in sorted(events):
            if kind in fill_motors:
                last_fill = time_ms
            elif last_fill is not None and time_ms > last_fill:
                delay = time_ms - last_fill
                if delays[kind] is None or delay < delays[kind]:
                    delays[kind] = delay
    return {
        "spikes": totals,
        "spikes_between_wet_samples": wet_totals,
        "shortest_fill_to_empty_delay_ms": delays,
    }


def replay(folder, *, include_published_leading=False):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["config"].get("tastant", "sugar") not in {"sugar", "both"}:
        raise ValueError("This replay requires a sugar trial with recorded mouth contact")
    trace = read_rows(folder / "trace.jsonl")
    motors = read_rows(folder / "pump-inputs.jsonl")
    if not trace or len(trace) != len(motors):
        raise ValueError("Each contact sample requires its recorded motor sample")
    fill_motors = DORSAL_FILL_MOTORS
    if include_published_leading:
        if any(PUBLISHED_LEADING_MOTOR not in step["groups"] for step in motors):
            raise ValueError("This replay requires a recorded published MN12V motor group")
        fill_motors = (*fill_motors, PUBLISHED_LEADING_MOTOR)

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
        fill = any(any(groups[kind]["spikes"]) for kind in fill_motors)
        empty = any(any(groups[kind]["spikes"]) for kind in EMPTY_MOTORS)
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

    result = {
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
    if include_published_leading:
        result["fill_motor_groups"] = fill_motors
    timing = spike_timing(trace, motors, fill_motors)
    if timing is not None:
        result["recorded_spike_timing"] = timing
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument(
        "--include-published-leading", action="store_true",
        help="Include the recorded, published MaleCNS MN12V match in the offline replay.",
    )
    args = parser.parse_args()
    for folder in args.folders:
        result = replay(folder, include_published_leading=args.include_published_leading)
        print(json.dumps({"trial": folder.name, **result}))


if __name__ == "__main__":
    main()
