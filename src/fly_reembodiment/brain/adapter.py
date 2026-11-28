"""Brian2 runtime adapter for Shiu/Eon canonical LIF equations.

Equations/parameters follow eonsystemspbc/fly-brain pinned in data.py and
Shiu et al., Nature 2024. Brian2 owns integration, refractory handling, and
synaptic delay queues; this module does not implement a numerical simulator.
"""

from pathlib import Path
from threading import RLock

import numpy as np
import pandas as pd

from .data import validate_manifest

_BRIAN_LOCK = RLock()  # Runtime RNG/device state is process-global in Brian2.


def shuffle_connectivity(pre, post, weights, *, seed):
    """Permute target stubs, preserving degree counts and source signed strength.

    Preserves per-node in/out edge counts, each source's outgoing weight multiset,
    and global signed weight distribution. Does NOT preserve target strength,
    motifs, self-loop count, or simple-graph uniqueness (parallel edges allowed).
    """
    return (
        np.array(pre, copy=True),
        np.random.default_rng(seed).permutation(post),
        np.array(weights, copy=True),
    )


class FlyWireBrain:
    """One persistent connectome network, with strict string FlyWire identifiers.

    ``neuron_ids`` selects an induced subgraph; absent means all 138639 neurons.
    ``silence`` suppresses spikes and zeros all incident connections until reset.
    Stimulus rates are Bernoulli/Poisson drive in Hz, not clamped output rates.
    """

    def __init__(
        self,
        dataset_path,
        readout_ids,
        *,
        neuron_ids=None,
        seed=0,
        shuffled_seed=None,
        codegen_target="numpy",
        allow_synthetic=False,
    ):
        import brian2 as b2

        if not allow_synthetic:  # a real whole brain: at most four at once on this PC
            from ..slots import acquire_brain_slot

            acquire_brain_slot("FlyWireBrain")
        if codegen_target not in {"numpy", "cython"}:
            raise ValueError("codegen_target must be numpy or cython (CPU runtime)")
        self._b2 = b2
        self.dataset_path = Path(dataset_path).expanduser()
        manifest = validate_manifest(self.dataset_path, allow_synthetic)
        frame = pd.read_csv(self.dataset_path / "2025_Completeness_783.csv", dtype=str)
        all_ids = frame.iloc[:, 0].tolist()
        if len(set(all_ids)) != len(all_ids):
            raise ValueError("Duplicate neuron IDs in completeness data")
        all_index = {value: index for index, value in enumerate(all_ids)}
        selected_ids = list(neuron_ids) if neuron_ids is not None else all_ids
        self._validate_ids(selected_ids, all_index)
        if not selected_ids or len(set(selected_ids)) != len(selected_ids):
            raise ValueError("neuron_ids must be nonempty and unique")
        self.neuron_ids = tuple(selected_ids)
        self._index = {value: index for index, value in enumerate(self.neuron_ids)}
        self.readout_ids = tuple(readout_ids)
        self._validate_ids(self.readout_ids, self._index)
        if not self.readout_ids or len(set(self.readout_ids)) != len(self.readout_ids):
            raise ValueError("readout_ids must be nonempty and unique")
        con = pd.read_parquet(
            self.dataset_path / "2025_Connectivity_783.parquet",
            columns=["Presynaptic_Index", "Postsynaptic_Index", "Excitatory x Connectivity"],
        )
        pre = con["Presynaptic_Index"].to_numpy(dtype=np.int64)
        post = con["Postsynaptic_Index"].to_numpy(dtype=np.int64)
        weights = con["Excitatory x Connectivity"].to_numpy(dtype=float)
        if (
            np.any(pre < 0)
            or np.any(post < 0)
            or np.any(pre >= len(all_ids))
            or np.any(post >= len(all_ids))
            or not np.isfinite(weights).all()
        ):
            raise ValueError("Invalid connectivity indices/weights")
        if neuron_ids is not None:
            remap = np.full(len(all_ids), -1, dtype=np.int64)
            remap[[all_index[n] for n in selected_ids]] = np.arange(len(selected_ids))
            keep = (remap[pre] >= 0) & (remap[post] >= 0)
            pre, post, weights = remap[pre[keep]], remap[post[keep]], weights[keep]
        if shuffled_seed is not None:
            pre, post, weights = shuffle_connectivity(pre, post, weights, seed=shuffled_seed)
        self._pre, self._post = pre, post
        self.dt_s = 0.0001
        self._seed = int(seed)
        self.metadata = {
            "backend": "brian2-runtime",
            "brian2_version": b2.__version__,
            "codegen_target": codegen_target,
            "dataset_kind": manifest["kind"],
            "provenance": manifest,
            "neuron_count": len(selected_ids),
            "edge_count": len(pre),
            "full_neuron_count": len(all_ids),
            "induced_subgraph": neuron_ids is not None,
            "dt_s": self.dt_s,
            "synaptic_delay_s": 0.0018,
            "seed": self._seed,
            "shuffled_seed": shuffled_seed,
            "silencing": "spike suppression and zero incident weights",
            "stimulus": "per-neuron independent Bernoulli Poisson voltage drive, 68.75 mV per event",
        }
        code = b2.NumpyCodeObject if codegen_target == "numpy" else b2.CythonCodeObject
        clock = b2.Clock(dt=self.dt_s * b2.second)
        params = {
            "v_0": -52 * b2.mV,
            "v_rst": -52 * b2.mV,
            "v_th": -45 * b2.mV,
            "t_mbr": 20 * b2.ms,
            "tau": 5 * b2.ms,
            "drive_weight": 68.75 * b2.mV,
        }
        with _BRIAN_LOCK:
            self._neurons = b2.NeuronGroup(
                len(selected_ids),
                """
                dv/dt = (v_0 - v + g) / t_mbr : volt (unless refractory)
                dg/dt = -g / tau : volt (unless refractory)
                rfc : second
                silenced : boolean
                """,
                threshold="v > v_th and not silenced",
                reset="v = v_rst; g = 0*mV",
                refractory="rfc",
                method="linear",
                namespace=params,
                clock=clock,
                codeobj_class=code,
            )
            self._neurons.v = -52 * b2.mV
            self._neurons.g = 0 * b2.mV
            self._neurons.rfc = 2.2 * b2.ms
            self._synapses = b2.Synapses(
                self._neurons,
                self._neurons,
                "w : volt",
                on_pre="g_post += w",
                delay=1.8 * b2.ms,
                clock=clock,
                codeobj_class=code,
            )
            if len(pre):
                self._synapses.connect(i=pre, j=post)
                self._synapses.w = weights * 0.275 * b2.mV
            else:
                self._synapses.active = False
            self._inputs = b2.PoissonGroup(
                len(selected_ids), rates=0 * b2.Hz, clock=clock, codeobj_class=code
            )
            self._drive = b2.Synapses(
                self._inputs,
                self._neurons,
                "drive_w : volt",
                on_pre="v_post += drive_w * int(not silenced_post)",
                clock=clock,
                codeobj_class=code,
            )
            self._drive.connect(j="i")
            self._drive.drive_w = params["drive_weight"]
            self._monitor = b2.SpikeMonitor(self._neurons, record=False, codeobj_class=code)
            self._network = b2.Network(
                self._neurons, self._synapses, self._inputs, self._drive, self._monitor
            )
            self._network.store("initial")
            self.reset(seed=seed)

    @staticmethod
    def _validate_ids(ids, index):
        for value in ids:
            if not isinstance(value, str):
                raise TypeError(
                    "FlyWire neuron IDs must be strings, never floating-point or numeric IDs"
                )
            if value not in index:
                raise KeyError(f"Neuron ID not in loaded circuit: {value}")

    @property
    def time_s(self):
        return float(self._network.t / self._b2.second)

    def reset(self, seed=None):
        """Clear all activity, delay queues, silencing and counts; reset local RNG."""
        b2 = self._b2
        with _BRIAN_LOCK:
            self._network.restore("initial")
            if seed is not None:
                self._seed = int(seed)
            external = b2.get_device().get_random_state()
            try:
                b2.seed(self._seed)
                self._random_state = b2.get_device().get_random_state()
            finally:
                b2.get_device().set_random_state(external)
        self.metadata["seed"] = self._seed
        self.metadata["silenced_ids"] = []
        self.metadata["scaled_connections"] = []
        self.metadata["drive_weights"] = []
        self.metadata["clamped_inputs"] = []
        self.last_spike_counts = dict.fromkeys(self.readout_ids, 0)

    def step(self, duration_s, stimulus_rates_hz):
        """Advance the same Brian2 Network and return this window's selected Hz."""
        b2 = self._b2
        if not np.isfinite(duration_s) or duration_s <= 0:
            raise ValueError("duration_s must be finite and positive")
        ticks = duration_s / self.dt_s
        if not np.isclose(ticks, round(ticks), rtol=0, atol=1e-8):
            raise ValueError("duration_s must be an integer multiple of dt_s=0.0001")
        self._validate_ids(stimulus_rates_hz, self._index)
        rates = np.zeros(len(self.neuron_ids))
        for value, rate in stimulus_rates_hz.items():
            if not np.isfinite(rate) or rate < 0 or rate > 1 / self.dt_s:
                raise ValueError("stimulus rate must be finite and in [0, 10000] Hz")
            rates[self._index[value]] = rate
        with _BRIAN_LOCK:
            self._inputs.rates = rates * b2.Hz
            # Forced neurons (each input event is a spike) have no refractory period;
            # neurons with a weaker background drive keep theirs.
            forced = np.asarray(self._drive.drive_w[:] / b2.mV) >= 68.75 - 1e-9
            self._neurons.rfc = np.where((rates > 0) & forced, 0, 0.0022) * b2.second
            before = np.asarray(self._monitor.count[:], dtype=np.int64).copy()
            external = b2.get_device().get_random_state()
            b2.get_device().set_random_state(self._random_state)
            try:
                self._network.run(round(ticks) * self.dt_s * b2.second, namespace={})
                self._random_state = b2.get_device().get_random_state()
            finally:
                b2.get_device().set_random_state(external)
            counts = np.asarray(self._monitor.count[:], dtype=np.int64) - before
        self.last_spike_counts = {
            value: int(counts[self._index[value]]) for value in self.readout_ids
        }
        return {value: count / duration_s for value, count in self.last_spike_counts.items()}

    def silence(self, ids):
        """Silence supplied string IDs until reset, including already queued drive."""
        ids = list(ids)
        self._validate_ids(ids, self._index)
        indices = np.array([self._index[value] for value in ids], dtype=int)
        with _BRIAN_LOCK:
            self._neurons.silenced[indices] = True
            self._neurons.v[indices] = -52 * self._b2.mV
            self._neurons.g[indices] = 0 * self._b2.mV
            if len(self._pre):
                incident = np.flatnonzero(
                    np.isin(self._pre, indices) | np.isin(self._post, indices)
                )
                self._synapses.w[incident] = 0 * self._b2.mV
        self.metadata["silenced_ids"] = sorted(set(self.metadata["silenced_ids"]) | set(ids))

    def clamp_inputs(self, ids, *, label):
        """Remove every brain connection onto the listed neurons, until reset.

        For receptor neurons: their spikes start in the sense organ, so their rate is set
        by the stimulus alone. Brain input onto receptor terminals (e.g. presynaptic
        inhibition) changes how much they release, not whether they fire, but in this
        point-neuron model it would suppress forced spikes. Returns the number of rows.
        """
        ids = list(ids)
        self._validate_ids(ids, self._index)
        indices = np.array([self._index[value] for value in ids], dtype=int)
        rows = np.flatnonzero(np.isin(self._post, indices)) if len(self._post) else []
        with _BRIAN_LOCK:
            if len(rows):
                self._synapses.w[rows] = 0 * self._b2.mV
        self.metadata.setdefault("clamped_inputs", []).append(
            {"label": label, "neurons": len(indices), "rows": len(rows)}
        )
        return len(rows)

    def set_drive_weight(self, ids, weight_mV, *, label):
        """Make the Poisson stimulus of the listed neurons a background drive of
        ``weight_mV`` per input event instead of a forced spike (68.75 mV), until reset.

        A recorded model change, e.g. a tonic depolarization standing in for inputs the
        model lacks. Returns the number of neurons changed.
        """
        ids = list(ids)
        self._validate_ids(ids, self._index)
        if not np.isfinite(weight_mV) or not 0 <= weight_mV <= 68.75:
            raise ValueError("weight_mV must be finite and in [0, 68.75]")
        indices = np.array([self._index[value] for value in ids], dtype=int)
        with _BRIAN_LOCK:
            self._drive.drive_w[indices] = weight_mV * self._b2.mV
        self.metadata.setdefault("drive_weights", []).append(
            {"label": label, "weight_mV": float(weight_mV), "neurons": len(indices)}
        )
        return len(indices)

    def scale_connections(self, pairs, factor, *, label):
        """Multiply the weights of the listed (pre_id, post_id) connections until reset.

        An explicit, recorded model change for sensitivity experiments, such as the
        measured ipsilateral release asymmetry of bilateral olfactory receptor neurons.
        The connectivity data itself is not altered. Returns the number of scaled rows.
        """
        if not np.isfinite(factor) or factor < 0:
            raise ValueError("factor must be finite and nonnegative")
        pairs = list(pairs)
        self._validate_ids([p for pair in pairs for p in pair], self._index)
        n = len(self.neuron_ids)
        wanted = np.array([self._index[a] * n + self._index[b] for a, b in pairs], dtype=np.int64)
        rows = np.flatnonzero(np.isin(self._pre * n + self._post, wanted))
        with _BRIAN_LOCK:
            self._synapses.w[rows] = self._synapses.w[rows] * factor
        self.metadata.setdefault("scaled_connections", []).append(
            {"label": label, "factor": float(factor), "pairs": len(pairs), "rows": len(rows)}
        )
        return len(rows)

    def scale_all_weights(self, factors, *, label):
        """Multiply every connection row's weight by ``factors[row]`` until reset.

        ``factors`` follows the loaded connection order; for the full brain that is the
        connectivity file's row order. Recorded in metadata; the data is not altered.
        """
        factors = np.asarray(factors, dtype=float)
        if factors.shape != self._pre.shape:
            raise ValueError("factors must have one entry per loaded connection row")
        if not np.isfinite(factors).all() or np.any(factors < 0):
            raise ValueError("factors must be finite and nonnegative")
        with _BRIAN_LOCK:
            self._synapses.w = self._synapses.w[:] * factors
        self.metadata.setdefault("scaled_connections", []).append(
            {
                "label": label,
                "rows": int(np.sum(factors != 1.0)),
                "factor_min": float(factors.min()),
                "factor_max": float(factors.max()),
            }
        )

    def state_snapshot(self):
        """Copied physical state for diagnostics; delay/RNG remain owned by Brian2."""
        return {
            "time_s": self.time_s,
            "voltage_mV": np.asarray(self._neurons.v[:] / self._b2.mV).copy(),
            "synaptic_mV": np.asarray(self._neurons.g[:] / self._b2.mV).copy(),
            "refractory_s": np.asarray(self._neurons.rfc[:] / self._b2.second).copy(),
        }
