#!/usr/bin/env python3
"""Summarise olfactory_trace.py runs layer by layer, from relay to steering neurons.

Layers follow the shortest excitatory routes (connections with at least
``--min-synapses`` synapses) from the stimulated glomeruli's relay neurons to DNa01 and
DNa02: layer 0 is the relay neurons, layer n the neurons n steps downstream that lie on
a route at most one step longer than the shortest. For each layer and brain side it
reports the mean firing rate with odor on the left and on the right antenna.

Several run folders with the same settings are pooled. The steering difference per
trial is (DNa01 + DNa02 left) - (DNa01 + DNa02 right) spikes, as the closed loop
decodes it; left- and right-antenna trials are compared with a two-sided Mann-Whitney
U test.

    uv run --frozen python scripts/olfactory_trace_summary.py runs/olf-trace/confirm/seeds-* \\
        --output runs/olf-trace/confirm/summary.json
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path
from scipy.stats import mannwhitneyu

from fly_reembodiment.brain import antennal_lobe as al

DATASET = Path.home() / ".cache/fly-reembodiment/data/flywire-v783"
STEERING = ("DNa01", "DNa02")
SETTINGS = ("variant", "k", "glomeruli", "rate_hz", "duration_s", "ipsi_boost")
OPTIONAL = {"other_fraction": 0.0, "feedback_scale": 1.0, "balanced": True}


def layers(table: pd.DataFrame, ids: list[str], glomeruli, min_synapses: int) -> np.ndarray:
    """Layer index per neuron (completeness order); -1 for neurons not on a route."""
    con = pd.read_parquet(
        DATASET / "2025_Connectivity_783.parquet",
        columns=["Presynaptic_Index", "Postsynaptic_Index", "Connectivity", "Excitatory"],
    )
    keep = (con.Excitatory.to_numpy() > 0) & (con.Connectivity.to_numpy() >= min_synapses)
    n = len(ids)
    graph = csr_matrix(
        (np.ones(keep.sum()), (con.Presynaptic_Index[keep], con.Postsynaptic_Index[keep])),
        shape=(n, n),
    )
    cell_type = table.cell_type.reindex(ids).fillna("")
    relay = (table.cell_class.reindex(ids) == "ALPN").to_numpy() & np.isin(
        al.glomerulus(cell_type), list(glomeruli)
    )
    target = cell_type.isin(STEERING).to_numpy()
    forward = shortest_path(graph, unweighted=True, indices=np.flatnonzero(relay)).min(0)
    backward = shortest_path(graph.T.tocsr(), unweighted=True, indices=np.flatnonzero(target))
    total = forward + backward.min(0)
    best = total[np.isfinite(total)].min()
    on_route = np.isfinite(total) & (total <= best + 1)
    return np.where(on_route, forward, -1).astype(int)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--min-synapses", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    reports = [OPTIONAL | json.loads((r / "report.json").read_text("utf-8")) for r in args.runs]
    report = reports[0]
    for other in reports[1:]:
        if any(other[key] != report[key] for key in (*SETTINGS, *OPTIONAL)):
            raise ValueError("runs to pool must share settings: " + ", ".join(SETTINGS))
    counts = np.concatenate([np.load(r / "counts.npz")["counts"] for r in args.runs])
    trials = [t for r in reports for t in r["trials"]]
    hz = counts / report["duration_s"]
    ids = pd.read_csv(DATASET / "2025_Completeness_783.csv", dtype=str).iloc[:, 0].tolist()
    table = al.load_annotations(DATASET).reindex(ids)
    layer = layers(table, ids, report["glomeruli"], args.min_synapses)
    side = table.side.fillna("").to_numpy()
    cell_type = table.cell_type.fillna("").to_numpy()
    antenna = np.array([t["antenna"] for t in trials])
    out = {
        "runs": [str(r) for r in args.runs],
        "settings": {key: report[key] for key in (*SETTINGS, *OPTIONAL)},
        "seeds": {a: [t["seed"] for t in trials if t["antenna"] == a] for a in ("left", "right")},
        "layers": [],
    }
    for n in range(layer.max() + 1):
        entry = {"layer": n, "neurons": int((layer == n).sum())}
        for hemi in ("left", "right"):
            m = (layer == n) & (side == hemi)
            entry[f"{hemi} side neurons, Hz with odor left/right"] = [
                round(float(hz[antenna == a][:, m].mean()), 2) for a in ("left", "right")
            ]
        mean = hz[:, layer == n].mean(0)
        top = np.argsort(mean)[::-1][:6]
        entry["most active"] = [
            f"{cell_type[layer == n][i] or '?'} {side[layer == n][i]} {mean[i]:.0f} Hz"
            for i in top
            if mean[i] > 0
        ]
        out["layers"].append(entry)
    steer = {}
    for t in STEERING:
        for hemi in ("left", "right"):
            m = (cell_type == t) & (side == hemi)
            steer[f"{t} {hemi}"] = [
                round(float(hz[antenna == a][:, m].mean()), 1) for a in ("left", "right")
            ]
    out["steering Hz with odor left/right"] = steer
    steering = np.isin(cell_type, STEERING)
    difference = counts[:, steering & (side == "left")].sum(1) - counts[
        :, steering & (side == "right")
    ].sum(1)
    a, b = difference[antenna == "left"].tolist(), difference[antenna == "right"].tolist()
    test = {"odor left": a, "odor right": b}
    if a and b:
        same = len(set(a + b)) == 1
        test |= {
            "median left": float(np.median(a)),
            "median right": float(np.median(b)),
            "p_two_sided": 1.0 if same else float(mannwhitneyu(a, b).pvalue),
        }
    out["steering difference, spikes"] = test
    text = json.dumps(out, indent=1)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
