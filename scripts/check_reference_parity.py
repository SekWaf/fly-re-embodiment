#!/usr/bin/env python3
"""Optional deterministic Brian2 reference comparison on real FlyWire data.

The reference uses explicit Eon/Shiu constants and PoissonInput, independently
of adapter parameters and private state. Its graph is reconstructed from exact
root endpoints and sign * count, rather than the adapter's index/product columns.
10,000 Hz makes each input event deterministic (p=1 at dt=0.1 ms); this is a
numerical scheduler/integration check, never a biological operating condition.

Reference: eonsystemspbc/fly-brain, commit
a3db62f9436074e485c0278290c2164ed6150808, code/run_brian2_cuda.py.
"""

import argparse
import hashlib
import inspect
import json
import platform
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

import brian2 as b2
import numpy as np
import pandas as pd
import pyarrow
import pyarrow.parquet as pq

from fly_reembodiment.brain import FlyWireBrain


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_reference_graph(dataset, circuit, verify_data=False):
    """Independently extract exact root-endpoint edges; optionally audit every row."""
    ids = circuit["neuron_ids"]
    for field in ("neuron_ids", "input_ids", "readout_ids"):
        values = circuit[field]
        if not values or any(not isinstance(x, str) or not x.isdecimal() for x in values):
            raise ValueError(f"{field} must contain exact decimal-string root IDs")
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate IDs in {field}")
        if not set(values) <= set(ids):
            raise ValueError(f"{field} contains roots outside neuron_ids")
    all_ids = pd.read_csv(dataset / "2025_Completeness_783.csv", dtype=str).iloc[:, 0]
    if all_ids.duplicated().any() or not set(ids) <= set(all_ids):
        raise ValueError("Invalid completeness roots or circuit membership")
    all_roots = np.array([int(x) for x in all_ids], dtype=np.int64)
    selected_roots = np.array([int(x) for x in ids], dtype=np.int64)
    root_to_local = {int(root): i for i, root in enumerate(ids)}
    columns = ["Presynaptic_ID", "Postsynaptic_ID", "Connectivity", "Excitatory"]
    if verify_data:
        columns += ["Presynaptic_Index", "Postsynaptic_Index", "Excitatory x Connectivity"]
    parquet = pq.ParquetFile(dataset / "2025_Connectivity_783.parquet")
    audit = {
        "performed": verify_data,
        "rows_checked": 0,
        "root_index_mismatches": 0,
        "signed_count_mismatches": 0,
        "invalid_index_rows": 0,
        "invalid_sign_rows": 0,
    }
    pre_parts, post_parts, weight_parts = [], [], []
    for batch in parquet.iter_batches(batch_size=1_000_000, columns=columns):
        frame = batch.to_pandas()
        if any(frame[name].dtype != np.dtype("int64") for name in columns):
            raise ValueError("Expected exact int64 connectivity columns")
        pre = frame["Presynaptic_ID"].to_numpy()
        post = frame["Postsynaptic_ID"].to_numpy()
        counts = frame["Connectivity"].to_numpy()
        sign = frame["Excitatory"].to_numpy()
        if np.any(counts <= 0):
            raise ValueError("Nonpositive source synapse counts")
        weights = sign * counts
        if verify_data:
            ipre = frame["Presynaptic_Index"].to_numpy()
            ipost = frame["Postsynaptic_Index"].to_numpy()
            valid = (ipre >= 0) & (ipost >= 0) & (ipre < len(all_ids)) & (ipost < len(all_ids))
            audit["rows_checked"] += len(frame)
            audit["invalid_index_rows"] += int((~valid).sum())
            audit["root_index_mismatches"] += int(
                (
                    (pre[valid] != all_roots[ipre[valid]])
                    | (post[valid] != all_roots[ipost[valid]])
                ).sum()
            )
            audit["signed_count_mismatches"] += int(
                (weights != frame["Excitatory x Connectivity"].to_numpy()).sum()
            )
            audit["invalid_sign_rows"] += int((~np.isin(sign, [-1, 1])).sum())
        keep = np.isin(pre, selected_roots) & np.isin(post, selected_roots)
        pre_parts.append(np.array([root_to_local[int(x)] for x in pre[keep]], dtype=np.int64))
        post_parts.append(np.array([root_to_local[int(x)] for x in post[keep]], dtype=np.int64))
        weight_parts.append(weights[keep])
    audit["passed"] = (
        not any(
            audit[k]
            for k in (
                "root_index_mismatches",
                "signed_count_mismatches",
                "invalid_index_rows",
                "invalid_sign_rows",
            )
        )
        if verify_data
        else None
    )
    return (
        np.concatenate(pre_parts),
        np.concatenate(post_parts),
        np.concatenate(weight_parts),
        audit,
    )


def canonical_reference(ids, input_ids, readout_ids, pre, post, signed_count):
    """Explicit canonical parameters; never read numerical values from the adapter."""
    b2.prefs.codegen.target = "numpy"
    clock = b2.Clock(dt=0.1 * b2.ms)
    params = {
        "v_0": -52 * b2.mV,
        "v_rst": -52 * b2.mV,
        "v_th": -45 * b2.mV,
        "t_mbr": 20 * b2.ms,
        "tau": 5 * b2.ms,
    }
    neurons = b2.NeuronGroup(
        len(ids),
        "dv/dt = (v_0 - v + g) / t_mbr : volt (unless refractory)\n"
        "dg/dt = -g / tau : volt (unless refractory)\nrfc : second",
        method="linear",
        threshold="v > v_th",
        reset="v = v_rst; g = 0*mV",
        refractory="rfc",
        namespace=params,
        clock=clock,
        codeobj_class=b2.NumpyCodeObject,
    )
    neurons.v = -52 * b2.mV
    neurons.g = 0 * b2.mV
    neurons.rfc = 2.2 * b2.ms
    synapses = b2.Synapses(
        neurons,
        neurons,
        "w : volt",
        on_pre="g_post += w",
        delay=1.8 * b2.ms,
        clock=clock,
        codeobj_class=b2.NumpyCodeObject,
    )
    if len(pre):
        synapses.connect(i=pre, j=post)
        synapses.w = signed_count * 0.275 * b2.mV
    else:
        synapses.active = False
    index = {root: i for i, root in enumerate(ids)}
    poisson = []
    for root in input_ids:
        i = index[root]
        poisson.append(
            b2.PoissonInput(
                neurons[i],
                "v",
                N=1,
                rate=10_000 * b2.Hz,
                weight=0.275 * 250 * b2.mV,
            )
        )
        neurons[i].rfc = 0 * b2.ms
    monitor = b2.SpikeMonitor(neurons, record=False, codeobj_class=b2.NumpyCodeObject)
    network = b2.Network(neurons, synapses, monitor, *poisson)
    network.run(20 * b2.ms, namespace={})
    return {
        "voltage_mV": np.array(neurons.v[:] / b2.mV),
        "synaptic_mV": np.array(neurons.g[:] / b2.mV),
        "refractory_s": np.array(neurons.rfc[:] / b2.second),
        "readout_counts": {root: int(monitor.count[index[root]]) for root in readout_ids},
        "time_s": float(network.t / b2.second),
    }


def compare_states(adapter_state, adapter_counts, reference):
    checks = {
        "readout_counts_equal": adapter_counts == reference["readout_counts"],
        "time_equal": adapter_state["time_s"] == reference["time_s"],
    }
    for key in ("voltage_mV", "synaptic_mV", "refractory_s"):
        left, right = adapter_state[key], reference[key]
        checks[f"{key}_equal"] = bool(np.array_equal(left, right))
        checks[f"max_{key}_absolute_difference"] = float(np.max(np.abs(left - right)))
    checks["passed"] = all(value for key, value in checks.items() if key.endswith("equal"))
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--circuit", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--verify-data",
        action="store_true",
        help="Audit every source row's root/index and signed-count correspondence",
    )
    args = parser.parse_args()
    dataset, circuit_path, output = (
        p.expanduser().resolve()
        for p in (
            args.dataset,
            args.circuit,
            args.output,
        )
    )
    if output.exists():
        parser.error(f"Refusing to overwrite existing output: {output}")
    started = perf_counter()
    circuit = json.loads(circuit_path.read_text(encoding="utf-8"))
    pre, post, weights, audit = read_reference_graph(dataset, circuit, args.verify_data)
    brain = FlyWireBrain(
        dataset,
        circuit["readout_ids"],
        neuron_ids=circuit["neuron_ids"],
        seed=77,
        codegen_target="numpy",
    )
    brain.step(0.02, dict.fromkeys(circuit["input_ids"], 10_000.0))
    adapter_state, adapter_counts = brain.state_snapshot(), brain.last_spike_counts.copy()
    reference = canonical_reference(
        circuit["neuron_ids"], circuit["input_ids"], circuit["readout_ids"], pre, post, weights
    )
    comparison = compare_states(adapter_state, adapter_counts, reference)
    passed = comparison["passed"] and audit["passed"] is not False
    receipt = {
        "status": "complete",
        "passed": passed,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "purpose": "Deterministic numerical scheduler/integration parity only",
        "limitations": [
            "10000 Hz input gives p=1; it is not a biological operating stimulus",
            "No stochastic, whole-brain, physiological or behavioral equivalence claim",
            "Reference omits unused upstream reset statement w=0",
            "Silencing and changing stimulus/refractory policy are not compared",
        ],
        "reference_source": "https://github.com/eonsystemspbc/fly-brain/blob/"
        "a3db62f9436074e485c0278290c2164ed6150808/code/run_brian2_cuda.py",
        "canonical_parameters": {
            "dt_s": 0.0001,
            "duration_s": 0.02,
            "rest_reset_mV": -52,
            "threshold_mV": -45,
            "membrane_tau_ms": 20,
            "synaptic_tau_ms": 5,
            "refractory_ms": 2.2,
            "stimulated_refractory_ms": 0,
            "synaptic_delay_ms": 1.8,
            "synapse_gain_mV": 0.275,
            "poisson_gain_multiplier": 250,
            "input_rate_hz": 10000,
            "seed": 77,
        },
        "dataset_path": str(dataset),
        "circuit_path": str(circuit_path),
        "circuit_sha256": sha256(circuit_path),
        "script_sha256": sha256(__file__),
        "adapter_sha256": sha256(inspect.getfile(FlyWireBrain)),
        "dataset_sha256": {
            name: sha256(dataset / name)
            for name in (
                "2025_Completeness_783.csv",
                "2025_Connectivity_783.parquet",
            )
        },
        "versions": {
            "python": platform.python_version(),
            "brian2": b2.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "pyarrow": pyarrow.__version__,
        },
        "neuron_count": len(circuit["neuron_ids"]),
        "edge_count": len(pre),
        "data_audit": audit,
        "comparison": comparison,
        "adapter_readout_counts": adapter_counts,
        "reference_readout_counts": reference["readout_counts"],
        "wall_time_s": perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation also protects against races.
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"passed": passed, "output": str(output), "data_audit": audit}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
