#!/usr/bin/env python3
"""Run paired real-connectome neural controls without starting a body simulator."""

import argparse
import copy
import json
import platform
import sys
from pathlib import Path
from time import perf_counter

from fly_reembodiment.brain import FlyWireBrain


def peak_rss_bytes() -> int:
    """Peak resident memory of this process in bytes (Windows, macOS, Linux)."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ProcessMemoryCounters),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if not psapi.GetProcessMemoryInfo(
            kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(counters.PeakWorkingSetSize)
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak * (1 if sys.platform == "darwin" else 1024)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset", type=Path, default=Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
    )
    parser.add_argument(
        "--circuit",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "configs/circuits/grooming_ce_v783.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path.home() / ".cache/fly-reembodiment/results/brain_grooming_controls.json",
    )
    parser.add_argument("--duration", type=float, default=0.5)
    parser.add_argument("--rate", type=float, default=200.0)
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 43, 44])
    parser.add_argument("--shuffle-seed", type=int, default=42)
    parser.add_argument(
        "--full-brain",
        action="store_true",
        help="Load every real neuron; not whole-brain embodiment",
    )
    parser.add_argument(
        "--conditions",
        nargs="+",
        choices=["intact", "no_stimulus", "silence_aBN1", "silence_aDN1R", "shuffled"],
        default=["intact", "no_stimulus", "silence_aBN1", "silence_aDN1R", "shuffled"],
    )
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite existing evidence: {args.output}")
    circuit = json.loads(args.circuit.read_text(encoding="utf-8"))
    report = {
        "status": "incomplete",
        "label": "Real FlyWire v783 computational experiment; not biological or hardware validation",
        "command": sys.argv,
        "python": sys.version,
        "platform": platform.platform(),
        "duration_s": args.duration,
        "input_rate_hz": args.rate,
        "seeds": args.seeds,
        "shuffle_seed": args.shuffle_seed,
        "circuit": circuit,
        "full_brain": args.full_brain,
        "results": [],
        "model_metadata_by_condition": {},
        "shuffle_preserves": [
            "per-node incoming/outgoing edge counts",
            "per-source signed outgoing weight multiset",
            "global weights",
        ],
        "shuffle_does_not_preserve": [
            "target input strength",
            "motifs",
            "self-loop count",
            "unique edges",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    for condition in args.conditions:
        start = perf_counter()
        brain = FlyWireBrain(
            args.dataset,
            readout_ids=circuit["readout_ids"],
            neuron_ids=None if args.full_brain else circuit["neuron_ids"],
            seed=args.seeds[0],
            shuffled_seed=args.shuffle_seed if condition == "shuffled" else None,
        )
        setup_s = perf_counter() - start
        report["model_metadata_by_condition"][condition] = brain.metadata.copy()
        for seed in args.seeds:
            brain.reset(seed=seed)
            silenced = {
                "silence_aBN1": ["720575940630907434"],
                "silence_aDN1R": ["720575940616185531"],
            }.get(condition, [])
            brain.silence(silenced)
            rates = (
                {} if condition == "no_stimulus" else dict.fromkeys(circuit["input_ids"], args.rate)
            )
            start = perf_counter()
            output = brain.step(args.duration, rates)
            elapsed = perf_counter() - start
            row = {
                "condition": condition,
                "seed": seed,
                "stimulus_rate_hz": 0.0 if condition == "no_stimulus" else args.rate,
                "shuffled_seed": args.shuffle_seed if condition == "shuffled" else None,
                "readout_hz": output,
                "counts": brain.last_spike_counts,
                "silenced_ids": silenced,
                "model_metadata": copy.deepcopy(brain.metadata),
                "setup_wall_s": setup_s,
                "simulation_wall_s": elapsed,
                "simulated_seconds_per_wall_second": args.duration / elapsed,
            }
            report["results"].append(row)
            report["peak_process_rss_bytes"] = peak_rss_bytes()
            args.output.write_text(
                json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n"
            )
            print(
                json.dumps({key: value for key, value in row.items() if key != "model_metadata"}),
                flush=True,
            )
    report["status"] = "complete"
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(args.output)


if __name__ == "__main__":
    main()
