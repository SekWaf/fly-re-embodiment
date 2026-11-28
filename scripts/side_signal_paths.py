#!/usr/bin/env python3
"""Which neurons carry the odor side to the steering neurons DNa01/DNa02?

Reads saved one-sided odor trials (``scripts/olfactory_trace.py`` output folders:
``counts.npz`` + ``report.json``), computes each neuron's rate with odor on the left
antenna and on the right, and for each steering neuron lists the presynaptic neurons
whose side difference drives the steering neuron's side difference most:
contribution = sign x synapses x (rate with odor left - rate with odor right).
Synapse counts are the raw connectome counts (the run's balancing, receptor factor
and antennal-lobe cut are not applied), so contributions are approximate.

    uv run --frozen python scripts/side_signal_paths.py runs/olf-trace/confirm/seeds-* \\
        --output runs/side-paths/confirm.json
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fly_reembodiment.brain import antennal_lobe as al

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
STEERING = {
    "DNa01 left": "720575940627787609",
    "DNa01 right": "720575940644438551",
    "DNa02 left": "720575940629327659",
    "DNa02 right": "720575940604737708",
}


def load_trials(folders: list[Path]) -> tuple[np.ndarray, np.ndarray, float]:
    counts, sides, duration = [], [], None
    for folder in folders:
        report = json.loads((folder / "report.json").read_text("utf-8"))
        duration = report["duration_s"]
        counts.append(np.load(folder / "counts.npz")["counts"])
        sides += [t["antenna"] for t in report["trials"]]
    return np.vstack(counts) / duration, np.array(sides), duration


def describe(table: pd.DataFrame, root: str) -> str:
    if root not in table.index:
        return root
    row = table.loc[root]
    kind = row.get("cell_type") if isinstance(row.get("cell_type"), str) else row.get("cell_class")
    return f"{kind} {row.get('side', '')}".strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument(
        "--targets", nargs="+", help="cell types to analyse instead of DNa01/DNa02 (both sides)"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    rates, sides, duration = load_trials(args.folders)
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].to_numpy()
    index = {root: i for i, root in enumerate(ids)}
    left, right = rates[sides == "left"], rates[sides == "right"]
    diff = left.mean(0) - right.mean(0)  # Hz, odor left minus odor right
    spread = np.sqrt(left.var(0, ddof=1) / len(left) + right.var(0, ddof=1) / len(right))
    t = np.divide(diff, spread, out=np.zeros_like(diff), where=spread > 0)

    table = al.load_annotations(DATASET)
    rows = al.load_rows(DATASET)
    sign = np.where(rows.excitatory.to_numpy(), 1.0, -1.0)
    pre_index = rows.pre.map(index).to_numpy()

    result = {
        "trials": {"left": len(left), "right": len(right)},
        "duration_s": duration,
        "steering": {},
    }
    targets = STEERING
    if args.targets:
        chosen = table[table.cell_type.isin(args.targets)]
        targets = {f"{r.cell_type} {r.side} {root[-6:]}": root for root, r in chosen.iterrows()}
    for label, root in targets.items():
        k = index[root]
        mask = (rows.post == root).to_numpy()
        pre = pre_index[mask]
        drive = sign[mask] * rows.synapses.to_numpy()[mask]
        contribution = drive * diff[pre]
        order = np.argsort(-np.abs(contribution))[: args.top]
        result["steering"][label] = {
            "rate_odor_left_hz": float(left[:, k].mean()),
            "rate_odor_right_hz": float(right[:, k].mean()),
            "net_input_difference": float(contribution.sum()),
            "inputs_active": int(np.sum((left.mean(0)[pre] + right.mean(0)[pre]) > 0)),
            "inputs_total": len(pre),
            "top": [
                {
                    "neuron": rows.pre.to_numpy()[mask][j],
                    "type": describe(table, rows.pre.to_numpy()[mask][j]),
                    "signed_synapses": float(drive[j]),
                    "rate_left_hz": float(left.mean(0)[pre[j]]),
                    "rate_right_hz": float(right.mean(0)[pre[j]]),
                    "t": float(t[pre[j]]),
                    "contribution": float(contribution[j]),
                }
                for j in order
            ],
        }
    # Lateralized neurons by class: how many carry a clear side difference (|t| > 4).
    classes = table.reindex(ids).cell_class.fillna("unknown").to_numpy()
    lateral = np.abs(t) > 4
    active = (left.mean(0) + right.mean(0)) > 1
    by_class = (
        pd.DataFrame({"class": classes, "lateral": lateral, "active": active})
        .groupby("class")[["active", "lateral"]]
        .sum()
    )
    by_class = by_class[by_class.active > 0].sort_values("lateral", ascending=False)
    result["lateralized_by_class"] = {
        c: {"active": int(r.active), "lateralized": int(r.lateral)} for c, r in by_class.iterrows()
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=1), encoding="utf-8")
    for label, info in result["steering"].items():
        print(
            f"{label}: {info['rate_odor_left_hz']:.1f} Hz (odor left) / "
            f"{info['rate_odor_right_hz']:.1f} Hz (odor right); "
            f"{info['inputs_active']} of {info['inputs_total']} inputs active"
        )
        for item in info["top"][:8]:
            print(
                f"   {item['type']:<28} syn {item['signed_synapses']:+6.0f}  "
                f"L/R {item['rate_left_hz']:6.1f}/{item['rate_right_hz']:6.1f} Hz  "
                f"t {item['t']:+5.1f}  contrib {item['contribution']:+8.0f}"
            )
    print("lateralized (|t|>4) by class:", dict(list(result["lateralized_by_class"].items())[:12]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
