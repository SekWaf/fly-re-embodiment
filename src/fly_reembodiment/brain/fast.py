"""Compiled (numba) twin of the Brian2 adapter: the same equations, schedule and interface.

Why: on Windows without a C++ compiler Brian2 runs its numpy target, about 130 s of wall time
per second of whole-brain time. This module computes the same model with numba (already a
dependency), with no change to the equations:

* dv/dt = (v_0 - v + g) / t_mbr, dg/dt = -g / tau, both frozen while refractory; exact
  integration over dt (as Brian2's ``linear`` method);
* threshold v > v_th (not while refractory or silenced); reset v = v_rst, g = 0;
* inputs arriving while a neuron is refractory, or in the step it spikes, are dropped: Brian2
  makes every write to an ``(unless refractory)`` variable conditional on ``not_refractory``,
  synaptic ``g_post += w`` and drive ``v_post += ...`` included (brian2/groups/neurongroup.py,
  set_conditional_write);
* recurrent spikes add w = signed count x 0.275 mV to g of the target 1.8 ms (18 steps) later;
* Poisson stimulus: each step, an input event with probability rate x dt adds drive_w to v
  (68.75 mV forces a spike; neurons with a forced drive have no refractory period);
* per step, in Brian2's default order: integrate, threshold, deliver synapses (delayed
  recurrent and undelayed drive), reset.

One shortcut: a neuron within 1e-6 mV of rest (v and g) is set to rest and skipped until its
next input, so each step costs only the neurons away from rest.

Random numbers come from numba's generator seeded at ``reset``, so runs are reproducible for a
seed but are not the same draws as Brian2's: results agree statistically, not spike for spike.
Validated against Brian2 by scripts/fast_brain_check.py before any result relies on it.
One brain per process: numba's random state is process-wide.
"""

import hashlib
import math
from pathlib import Path

import numba
import numpy as np
import pandas as pd

from .data import validate_manifest

V0, V_RST, V_TH = -52.0, -52.0, -45.0  # mV
T_MBR, TAU = 0.020, 0.005  # s
FORCED_MV = 68.75
RESTING_PULSE_MV = 16.0
W_SCALE_MV = 0.275
DELAY_STEPS = 18  # 1.8 ms / 0.1 ms
REFRACTORY_STEPS = 22  # 2.2 ms / 0.1 ms
# A neuron within 1e-6 mV of rest in both v and g is set exactly to rest and skipped until its
# next input (Brian2 keeps integrating it; the difference is far below the 7 mV to threshold).
SNAP_MV = 1e-6
EDGE_BLOCK_ROWS = 1 << 20


@numba.njit(cache=True)
def _seed(seed):
    np.random.seed(seed)


@numba.njit(cache=True)
def _stable_source_order(pre, indptr, order):
    for source in pre:
        indptr[source + 1] += 1
    for source in range(1, len(indptr)):
        indptr[source] += indptr[source - 1]
    next_row = indptr[:-1].copy()
    for row, source in enumerate(pre):
        order[next_row[source]] = row
        next_row[source] += 1


@numba.njit(cache=True)
def _activate(i, active, is_active, n_active):
    if not is_active[i]:
        is_active[i] = True
        active[n_active] = i
        n_active += 1
    return n_active


@numba.njit(cache=True)
def _run(
    n_steps,
    t0,
    v,
    g,
    last_spike,
    rfc,
    silenced,
    active,
    is_active,
    n_active_box,
    ring_n,
    ring_ids,
    indptr,
    post,
    w,
    stim_idx,
    stim_p,
    stim_w,
    resting_idx,
    resting_events,
    counts,
    decay_v,
    decay_g,
    coupling,
    stp_u,
    stp_decay,
    stp_x,
    stp_last,
    gj_indptr,
    gj_nbr,
    gj_c,
    spike_time_columns,
    recorded_spikes,
):
    n = v.shape[0]
    has_gj = gj_nbr.shape[0] > 0
    gdv = np.zeros(n if has_gj else 1)
    gtouched = np.empty(n if has_gj else 1, dtype=np.int32)
    gflag = np.zeros(n if has_gj else 1, dtype=np.bool_)
    slots = ring_n.shape[0]
    spiking = np.empty(n, dtype=np.int32)
    n_active = n_active_box[0]
    # A cell cannot receive current on the tick when it spikes, even when
    # forced input disables its longer refractory period.
    refractory_ticks = np.maximum(rfc, 1)
    eligible_tick = last_spike + refractory_ticks
    for step in range(t0, t0 + n_steps):
        # groups + thresholds, over the neurons away from rest (all others stay at rest)
        slot = step % slots
        k = 0
        keep = 0
        for q in range(n_active):
            i = active[q]
            if step >= eligible_tick[i]:
                gi = g[i]
                u = v[i] - V0
                a = gi * coupling
                u = (u - a) * decay_v + a * decay_g
                gi = gi * decay_g
                v[i] = V0 + u
                g[i] = gi
                if v[i] > V_TH and not silenced[i]:
                    spiking[k] = i
                    k += 1
                    last_spike[i] = step
                    eligible_tick[i] = step + refractory_ticks[i]
                    counts[i] += 1
                    if recorded_spikes.shape[1]:
                        column = spike_time_columns[i]
                        if column >= 0:
                            recorded_spikes[step - t0, column] = True
                elif abs(u) < SNAP_MV and abs(gi) < SNAP_MV:
                    v[i] = V0
                    g[i] = 0.0
                    is_active[i] = False
                    continue
            active[keep] = i
            keep += 1
        n_active = keep
        if has_gj:
            # Electrical synapses: each coupled pair equalizes a fraction c of its voltage
            # difference per step (a neuron that just spiked is still above threshold here, so
            # its partners receive a spikelet). Pairs with an active end are visited once.
            nt = 0
            for q in range(n_active):
                a_ = active[q]
                for j in range(gj_indptr[a_], gj_indptr[a_ + 1]):
                    b_ = gj_nbr[j]
                    if is_active[b_] and b_ < a_:
                        continue
                    d = gj_c[j] * (v[a_] - v[b_])
                    gdv[a_] -= d
                    gdv[b_] += d
                    if not gflag[a_]:
                        gflag[a_] = True
                        gtouched[nt] = a_
                        nt += 1
                    if not gflag[b_]:
                        gflag[b_] = True
                        gtouched[nt] = b_
                        nt += 1
            for q in range(nt):
                i = gtouched[q]
                if (
                    not silenced[i]
                    and step >= eligible_tick[i]
                    and gdv[i] != 0.0
                ):
                    v[i] += gdv[i]
                    n_active = _activate(i, active, is_active, n_active)
                gdv[i] = 0.0
                gflag[i] = False
        ring_n[slot] = k
        ring_ids[slot, :k] = spiking[:k]
        # synapses: undelayed Poisson drive onto v
        for s in range(stim_idx.shape[0]):
            if np.random.random() < stim_p[s]:
                i = stim_idx[s]
                if not silenced[i] and step >= eligible_tick[i]:
                    v[i] += stim_w[s]
                    n_active = _activate(i, active, is_active, n_active)
        for s in range(resting_idx.shape[0]):
            i = resting_idx[s]
            if resting_events[step - t0, s] and not silenced[i] and step >= eligible_tick[i]:
                v[i] += RESTING_PULSE_MV
                n_active = _activate(i, active, is_active, n_active)
        # synapses: recurrent spikes from DELAY_STEPS ago onto g
        if step >= DELAY_STEPS:
            old = (step - DELAY_STEPS) % slots
            for q in range(ring_n[old]):
                pre = ring_ids[old, q]
                # Short-term depression (Tsodyks-Markram, per presynaptic neuron): a spike
                # after full recovery delivers the full weight; each spike uses a fraction
                # u of the remaining resources, which recover with the neuron's time constant.
                factor = 1.0
                if stp_u[pre] > 0.0:
                    t_spike = step - DELAY_STEPS
                    x = 1.0 - (1.0 - stp_x[pre]) * stp_decay[pre] ** (t_spike - stp_last[pre])
                    factor = x
                    stp_x[pre] = x * (1.0 - stp_u[pre])
                    stp_last[pre] = t_spike
                for j in range(indptr[pre], indptr[pre + 1]):
                    target = post[j]
                    if step >= eligible_tick[target]:
                        g[target] += w[j] * factor
                        n_active = _activate(target, active, is_active, n_active)
        # resets
        for q in range(k):
            i = spiking[q]
            v[i] = V_RST
            g[i] = 0.0
    n_active_box[0] = n_active


class FastBrain:
    """Drop-in for ``FlyWireBrain`` (full brain or induced subgraph), compiled with numba."""

    def __init__(
        self,
        dataset_path,
        readout_ids,
        *,
        neuron_ids=None,
        seed=0,
        shuffled_seed=None,
        allow_synthetic=False,
    ):
        from .adapter import FlyWireBrain, shuffle_connectivity

        if not allow_synthetic:  # a real whole brain: at most four at once on this PC
            from ..slots import acquire_brain_slot

            acquire_brain_slot("FastBrain")
        self._validate_ids = FlyWireBrain._validate_ids
        self.dataset_path = Path(dataset_path).expanduser()
        manifest = validate_manifest(self.dataset_path, allow_synthetic)
        frame = pd.read_csv(self.dataset_path / "2025_Completeness_783.csv", dtype=str)
        all_ids = frame.iloc[:, 0].tolist()
        all_index = {value: index for index, value in enumerate(all_ids)}
        selected_ids = list(neuron_ids) if neuron_ids is not None else all_ids
        self._validate_ids(selected_ids, all_index)
        con = pd.read_parquet(
            self.dataset_path / "2025_Connectivity_783.parquet",
            columns=["Presynaptic_Index", "Postsynaptic_Index", "Excitatory x Connectivity"],
        )
        pre = con["Presynaptic_Index"].to_numpy(dtype=np.int64)
        post = con["Postsynaptic_Index"].to_numpy(dtype=np.int64)
        weights = con["Excitatory x Connectivity"].to_numpy(dtype=float)
        del con
        if neuron_ids is not None:
            remap = np.full(len(all_ids), -1, dtype=np.int64)
            remap[[all_index[x] for x in selected_ids]] = np.arange(len(selected_ids))
            keep = (remap[pre] >= 0) & (remap[post] >= 0)
            pre, post, weights = remap[pre[keep]], remap[post[keep]], weights[keep]
        if shuffled_seed is not None:
            pre, post, weights = shuffle_connectivity(pre, post, weights, seed=shuffled_seed)
        self._initialize_graph(
            selected_ids,
            readout_ids,
            pre,
            post,
            weights,
            manifest,
            seed,
            len(all_ids),
            neuron_ids is not None,
            shuffled_seed,
        )

    @classmethod
    def from_signed_counts(
        cls, dataset_path, ids, readout_ids, pre, post, counts, provenance, *, seed=0
    ):
        """Run the same LIF dynamics on a documented published signed-count graph."""
        from ..slots import acquire_brain_slot
        from .adapter import FlyWireBrain

        acquire_brain_slot("FastBrain signed connectome")
        brain = cls.__new__(cls)
        brain._validate_ids = FlyWireBrain._validate_ids
        brain.dataset_path = Path(dataset_path).expanduser()
        if len(pre) != len(post) or len(pre) != len(counts) or not len(pre):
            raise ValueError("Signed connectome requires nonempty matching edge arrays")
        if min(pre.min(), post.min()) < 0 or max(pre.max(), post.max()) >= len(ids):
            raise ValueError("Signed connectome edge index is outside the neuron list")
        if not np.isfinite(counts).all():
            raise ValueError("Signed connectome weights must be finite")
        brain._initialize_graph(
            ids, readout_ids, pre, post, counts, provenance, seed, len(ids), False, None
        )
        return brain

    def _initialize_graph(
        self,
        selected_ids,
        readout_ids,
        pre,
        post,
        weights,
        manifest,
        seed,
        full_count,
        induced_subgraph,
        shuffled_seed,
    ):
        if not len(selected_ids) or len(set(selected_ids)) != len(selected_ids):
            raise ValueError("neuron_ids must be nonempty and unique")
        self.neuron_ids = tuple(selected_ids)
        self._index = {value: index for index, value in enumerate(self.neuron_ids)}
        self.readout_ids = tuple(readout_ids)
        self._validate_ids(self.readout_ids, self._index)
        self._readout_idx = np.array([self._index[r] for r in self.readout_ids], dtype=np.int64)
        n = len(selected_ids)
        if len(pre) and (pre.min() < 0 or pre.max() >= n):
            raise ValueError("Presynaptic edge index is outside the neuron list")
        self._pre, self._post = pre, post
        order_dtype = np.int32 if len(pre) <= np.iinfo(np.int32).max else np.int64
        self._order = np.empty(len(pre), dtype=order_dtype)
        self._indptr = np.zeros(n + 1, dtype=np.int64)
        # Group by source without allocating a second whole-graph integer array for sorting.
        # Preserve the input row order inside each source so summation is bit-for-bit stable.
        _stable_source_order(pre, self._indptr, self._order)
        self._csr_post = post[self._order].astype(np.int32, copy=False)
        self._w0 = weights * W_SCALE_MV
        self._csr_w = np.empty_like(self._w0)
        self.dt_s = 0.0001
        self._seed = int(seed)
        self.metadata = {
            "backend": "numba-fast (same equations as brian2-runtime; scripts/fast_brain_check.py)",
            "numba_version": numba.__version__,
            "dataset_kind": manifest["kind"],
            "provenance": manifest,
            "neuron_count": n,
            "edge_count": len(pre),
            "full_neuron_count": full_count,
            "induced_subgraph": induced_subgraph,
            "dt_s": self.dt_s,
            "synaptic_delay_s": DELAY_STEPS * self.dt_s,
            "seed": self._seed,
            "shuffled_seed": shuffled_seed,
            "silencing": "spike suppression and zero incident weights",
            "stimulus": "per-neuron independent Bernoulli Poisson voltage drive, 68.75 mV per event",
        }
        self._decay_v = math.exp(-self.dt_s / T_MBR)
        self._decay_g = math.exp(-self.dt_s / TAU)
        self._coupling = TAU / (TAU - T_MBR)
        self._resting_idx = np.empty(0, dtype=np.int64)
        self._resting_p = np.empty(0)
        self._resting_rng = None
        self.reset(seed=seed)

    @property
    def time_s(self):
        return self._t * self.dt_s

    def _sync_weights(self):
        for start in range(0, len(self._order), EDGE_BLOCK_ROWS):
            block = slice(start, start + EDGE_BLOCK_ROWS)
            self._csr_w[block] = self._w[self._order[block]]

    def reset(self, seed=None):
        """Clear all activity, delay queue, silencing, model changes and counts; reseed."""
        n = len(self.neuron_ids)
        if seed is not None:
            self._seed = int(seed)
        self._v = np.full(n, V0)
        self._g = np.zeros(n)
        self._last = np.full(n, -(10**9), dtype=np.int64)
        self._silenced = np.zeros(n, dtype=np.bool_)
        self._drive_w = np.full(n, FORCED_MV)
        self._active = np.zeros(n, dtype=np.int32)
        self._is_active = np.zeros(n, dtype=np.bool_)
        self._n_active = np.zeros(1, dtype=np.int64)
        self._ring_n = np.zeros(DELAY_STEPS + 1, dtype=np.int64)
        self._ring_ids = np.zeros((DELAY_STEPS + 1, n), dtype=np.int32)
        self._counts = np.zeros(n, dtype=np.int64)
        self._stp_u = np.zeros(n)  # 0: no short-term depression (the Shiu et al. model)
        self._stp_decay = np.ones(n)
        self._stp_x = np.ones(n)
        self._stp_last = np.full(n, -(10**9), dtype=np.int64)
        self._gj_indptr = np.zeros(n + 1, dtype=np.int64)
        self._gj_nbr = np.zeros(0, dtype=np.int32)
        self._gj_c = np.zeros(0)
        self._t = 0
        self._w = self._w0.copy()
        self._sync_weights()
        _seed(self._seed)
        if self._resting_rng is not None:
            self.seed_resting_firing(self._seed)
        self.metadata["seed"] = self._seed
        self.metadata["silenced_ids"] = []
        self.metadata["scaled_connections"] = []
        self.metadata["drive_weights"] = []
        self.metadata["clamped_inputs"] = []
        self.metadata["short_term_depression"] = []
        self.metadata["gap_junctions"] = []
        self.last_spike_counts = dict.fromkeys(self.readout_ids, 0)
        self.last_all_counts = np.zeros(n, dtype=np.int64)
        self.last_spike_times_s = dict.fromkeys(getattr(self, "_spike_time_ids", ()), ())

    def watch_spike_times(self, ids):
        """Record spike times within each step for the selected neurons."""
        ids = tuple(dict.fromkeys(ids))
        self._validate_ids(ids, self._index)
        columns = np.full(len(self.neuron_ids), -1, dtype=np.int32)
        columns[[self._index[cell] for cell in ids]] = np.arange(len(ids), dtype=np.int32)
        self._spike_time_ids = ids
        self._spike_time_columns = columns
        self.last_spike_times_s = dict.fromkeys(ids, ())

    _STATE_ARRAYS = (
        "_v",
        "_g",
        "_last",
        "_silenced",
        "_drive_w",
        "_active",
        "_is_active",
        "_n_active",
        "_ring_n",
        "_ring_ids",
        "_counts",
        "last_all_counts",
        "_stp_u",
        "_stp_decay",
        "_stp_x",
        "_stp_last",
    )

    def get_state(self) -> dict:
        """Everything that changes while the network runs, including numba's random
        state, so set_state() continues it exactly. Weights are not saved (set-up rebuilds
        them from the same settings); their hash is, and set_state() checks it."""
        from numba import _helperlib

        state = {name: getattr(self, name).copy() for name in self._STATE_ARRAYS}
        state |= {
            "t": self._t,
            "seed": self._seed,
            "last_spike_counts": dict(self.last_spike_counts),
            "last_spike_times_s": dict(self.last_spike_times_s),
            "rng": _helperlib.rnd_get_state(_helperlib.rnd_get_np_state_ptr()),
            "weights_sha256": hashlib.sha256(self._w).hexdigest(),
        }
        if self._resting_rng is not None:
            state["resting_rng"] = self._resting_rng.bit_generator.state
        return state

    def set_state(self, state: dict) -> None:
        from numba import _helperlib

        if hashlib.sha256(self._w).hexdigest() != state["weights_sha256"]:
            raise ValueError("The saved brain state belongs to different weights")
        for name in self._STATE_ARRAYS:
            if getattr(self, name).shape != state[name].shape:
                raise ValueError(f"Saved brain state {name} has the wrong shape")
            setattr(self, name, state[name].copy())
        self._t, self._seed = int(state["t"]), int(state["seed"])
        self.last_spike_counts = dict(state["last_spike_counts"])
        self.last_spike_times_s = {cell: tuple(state.get("last_spike_times_s", {}).get(cell, ()))
                                  for cell in getattr(self, "_spike_time_ids", ())}
        _helperlib.rnd_set_state(_helperlib.rnd_get_np_state_ptr(), state["rng"])
        if self._resting_rng is not None:
            self.seed_resting_firing(self._seed)
            if "resting_rng" in state:
                self._resting_rng.bit_generator.state = state["resting_rng"]

    def add_resting_firing(self, ids, hz):
        """Attach an independent Poisson voltage drive with the target's refractory intact.

        A pulse makes an isolated cell spike on the next tick. After a spike the
        mean interval is 22 unavailable ticks plus a geometric wait of mean 1/p.
        Solve for p from the requested output interval 1/(hz * dt).
        """
        self._validate_ids(ids, self._index)
        period = hz * self.dt_s
        if not 0 < period < 1 / (REFRACTORY_STEPS + 1):
            raise ValueError("resting_firing rate must be below the isolated refractory limit")
        idx = np.array([self._index[cell] for cell in ids], dtype=np.int64)
        if len(set(idx)) != len(idx) or np.intersect1d(self._resting_idx, idx).size:
            raise ValueError("a neuron may have only one resting_firing entry")
        resting_idx = np.concatenate((self._resting_idx, idx))
        order = np.argsort(resting_idx)
        p = period / (1.0 - REFRACTORY_STEPS * period)
        self._resting_idx = resting_idx[order]
        self._resting_p = np.concatenate((self._resting_p, np.full(len(ids), p)))[order]
        self.seed_resting_firing(self._seed)

    def seed_resting_firing(self, seed):
        """Rewind the separate drive stream for matched experiments."""
        self._resting_rng = np.random.default_rng([int(seed), 0x52524E])

    def step(self, duration_s, stimulus_rates_hz):
        """Advance the network and return this window's readout rates (Hz)."""
        if not np.isfinite(duration_s) or duration_s <= 0:
            raise ValueError("duration_s must be finite and positive")
        ticks = duration_s / self.dt_s
        if not np.isclose(ticks, round(ticks), rtol=0, atol=1e-8):
            raise ValueError("duration_s must be an integer multiple of dt_s=0.0001")
        self._validate_ids(stimulus_rates_hz, self._index)
        n = len(self.neuron_ids)
        rates = np.zeros(n)
        for value, rate in stimulus_rates_hz.items():
            if not np.isfinite(rate) or rate < 0 or rate > 1 / self.dt_s:
                raise ValueError("stimulus rate must be finite and in [0, 10000] Hz")
            rates[self._index[value]] = rate
        stim_idx = np.flatnonzero(rates > 0)
        forced = self._drive_w >= FORCED_MV - 1e-9
        rfc = np.where((rates > 0) & forced, 0, REFRACTORY_STEPS).astype(np.int64)
        if self._resting_rng is None:
            resting_events = np.empty((0, 0), dtype=np.bool_)
        else:
            resting_events = (
                self._resting_rng.random((round(ticks), len(self._resting_idx))) < self._resting_p
            )
        time_ids = getattr(self, "_spike_time_ids", ())
        time_columns = getattr(self, "_spike_time_columns", None)
        if time_columns is None:
            time_columns = np.empty(0, dtype=np.int32)
        recorded_spikes = np.zeros((round(ticks), len(time_ids)), dtype=np.bool_)
        before = self._counts.copy()
        _run(
            round(ticks),
            self._t,
            self._v,
            self._g,
            self._last,
            rfc,
            self._silenced,
            self._active,
            self._is_active,
            self._n_active,
            self._ring_n,
            self._ring_ids,
            self._indptr,
            self._csr_post,
            self._csr_w,
            stim_idx,
            rates[stim_idx] * self.dt_s,
            self._drive_w[stim_idx],
            self._resting_idx,
            resting_events,
            self._counts,
            self._decay_v,
            self._decay_g,
            self._coupling,
            self._stp_u,
            self._stp_decay,
            self._stp_x,
            self._stp_last,
            self._gj_indptr,
            self._gj_nbr,
            self._gj_c,
            time_columns,
            recorded_spikes,
        )
        self._t += round(ticks)
        counts = self._counts - before
        self.last_all_counts = counts
        self.last_spike_counts = dict(
            zip(self.readout_ids, counts[self._readout_idx].tolist(), strict=True)
        )
        self.last_spike_times_s = {
            cell: tuple((np.flatnonzero(recorded_spikes[:, column]) * self.dt_s).tolist())
            for column, cell in enumerate(time_ids)
        }
        return {value: c / duration_s for value, c in self.last_spike_counts.items()}

    def silence(self, ids):
        ids = list(ids)
        self._validate_ids(ids, self._index)
        idx = np.array([self._index[x] for x in ids], dtype=int)
        self._silenced[idx] = True
        self._v[idx] = V0
        self._g[idx] = 0.0
        self._w[np.isin(self._pre, idx) | np.isin(self._post, idx)] = 0.0
        self._sync_weights()
        self.metadata["silenced_ids"] = sorted(set(self.metadata["silenced_ids"]) | set(ids))

    def clamp_inputs(self, ids, *, label):
        ids = list(ids)
        self._validate_ids(ids, self._index)
        idx = np.array([self._index[x] for x in ids], dtype=int)
        rows = np.flatnonzero(np.isin(self._post, idx))
        self._w[rows] = 0.0
        self._sync_weights()
        self.metadata["clamped_inputs"].append(
            {"label": label, "neurons": len(idx), "rows": len(rows)}
        )
        return len(rows)

    def set_drive_weight(self, ids, weight_mV, *, label):
        ids = list(ids)
        self._validate_ids(ids, self._index)
        if not np.isfinite(weight_mV) or not 0 <= weight_mV <= FORCED_MV:
            raise ValueError("weight_mV must be finite and in [0, 68.75]")
        idx = np.array([self._index[x] for x in ids], dtype=int)
        self._drive_w[idx] = weight_mV
        self.metadata["drive_weights"].append(
            {"label": label, "weight_mV": float(weight_mV), "neurons": len(idx)}
        )
        return len(idx)

    def scale_connections(self, pairs, factor, *, label):
        if not np.isfinite(factor) or factor < 0:
            raise ValueError("factor must be finite and nonnegative")
        pairs = list(pairs)
        self._validate_ids([p for pair in pairs for p in pair], self._index)
        n = len(self.neuron_ids)
        wanted = np.array([self._index[a] * n + self._index[b] for a, b in pairs], dtype=np.int64)
        rows = np.flatnonzero(np.isin(self._pre * n + self._post, wanted))
        self._w[rows] *= factor
        self._sync_weights()
        self.metadata["scaled_connections"].append(
            {"label": label, "factor": float(factor), "pairs": len(pairs), "rows": len(rows)}
        )
        return len(rows)

    def set_depression(self, ids, u, tau_s, *, label):
        """Short-term depression of every output synapse of these presynaptic neurons:
        each spike uses fraction ``u`` of the remaining resources, which recover with time
        constant ``tau_s``; a spike after full recovery delivers the full weight."""
        if not (0 < u <= 1) or not (np.isfinite(tau_s) and tau_s > 0):
            raise ValueError("depression needs 0 < u <= 1 and a positive recovery time")
        self._validate_ids(ids, self._index)
        idx = np.array([self._index[x] for x in ids], dtype=int)
        self._stp_u[idx] = u
        self._stp_decay[idx] = math.exp(-self.dt_s / tau_s)
        self.metadata["short_term_depression"].append(
            {"label": label, "neurons": len(idx), "u": u, "tau_s": tau_s}
        )

    def add_gap_junctions(self, pairs, strengths, *, label):
        """Electrical synapses between neuron pairs (cumulative until ``reset``).

        ``strengths[k]`` is the coupling conductance of pair k in units of the neurons' leak
        conductance, so each step the pair equalizes ``strength * dt / 20 ms`` of its voltage
        difference. Gap junctions are symmetric."""
        pairs = list(pairs)
        strengths = np.asarray(strengths, dtype=float)
        if strengths.shape != (len(pairs),) or not np.isfinite(strengths).all():
            raise ValueError("strengths must be finite, one per pair")
        if np.any(strengths < 0):
            raise ValueError("strengths must be nonnegative")
        self._validate_ids([p for pair in pairs for p in pair], self._index)
        n = len(self.neuron_ids)
        a = np.array([self._index[x] for x, _ in pairs], dtype=np.int64)
        b = np.array([self._index[y] for _, y in pairs], dtype=np.int64)
        if np.any(a == b):
            raise ValueError("a neuron cannot be coupled to itself")
        c = strengths * self.dt_s / T_MBR
        # merge with any earlier junctions
        old_src = np.repeat(np.arange(n), np.diff(self._gj_indptr))
        src = np.concatenate([old_src, a, b])
        dst = np.concatenate([self._gj_nbr.astype(np.int64), b, a])
        cc = np.concatenate([self._gj_c, c, c])
        key = src * n + dst
        order = np.argsort(key, kind="stable")
        key, cc = key[order], cc[order]
        unique, first = np.unique(key, return_index=True)
        cc = np.add.reduceat(cc, first)
        src_u, dst_u = unique // n, unique % n
        row_sum = np.bincount(src_u, weights=cc, minlength=n)
        # Explicit stepping is stable only while a neuron gives away under 90% of its voltage
        # difference per step; couplings of an overloaded neuron are scaled down together
        # (symmetrically), which caps the total coupling of the most connected neurons.
        node_scale = 1.0 / np.maximum(1.0, row_sum / 0.9)
        pair_scale = np.minimum(node_scale[src_u], node_scale[dst_u])
        clipped = int((pair_scale < 1.0).sum()) // 2
        cc = cc * pair_scale
        row_sum = np.bincount(src_u, weights=cc, minlength=n)
        self._gj_indptr = np.zeros(n + 1, dtype=np.int64)
        np.cumsum(np.bincount(src_u, minlength=n), out=self._gj_indptr[1:])
        self._gj_nbr = dst_u.astype(np.int32)
        self._gj_c = cc
        self.metadata["gap_junctions"].append(
            {
                "label": label,
                "pairs": len(pairs),
                "strength_mean": float(strengths.mean()) if len(pairs) else 0.0,
                "max_row_sum": float(row_sum.max()),
                "pairs_scaled_down": clipped,
            }
        )
        return len(pairs)

    def scale_all_weights(self, factors, *, label):
        factors = np.asarray(factors, dtype=float)
        if factors.shape != self._pre.shape:
            raise ValueError("factors must have one entry per loaded connection row")
        if not np.isfinite(factors).all() or np.any(factors < 0):
            raise ValueError("factors must be finite and nonnegative")
        self._w *= factors
        self._sync_weights()
        self.metadata["scaled_connections"].append(
            {
                "label": label,
                "rows": int(np.sum(factors != 1.0)),
                "factor_min": float(factors.min()),
                "factor_max": float(factors.max()),
            }
        )

    def scale_weight_rows(self, rows, factors, *, label):
        """Scale selected rows with the same metadata as a full vector of factors."""
        rows = np.asarray(rows)
        factors = np.asarray(factors, dtype=float)
        if rows.ndim != 1 or rows.dtype.kind not in "iu" or rows.shape != factors.shape:
            raise ValueError("rows and factors must be matching vectors of indices and weights")
        if len(rows) and (
            rows[0] < 0 or rows[-1] >= len(self._w) or np.any(rows[1:] <= rows[:-1])
        ):
            raise ValueError("rows must be unique ascending connection indices")
        if not np.isfinite(factors).all() or np.any(factors < 0):
            raise ValueError("factors must be finite and nonnegative")
        self._w[rows] *= factors
        self._sync_weights()
        has_untouched = 1.0 if len(rows) < len(self._w) or not len(rows) else None
        self.metadata["scaled_connections"].append(
            {
                "label": label,
                "rows": int(np.count_nonzero(factors != 1.0)),
                "factor_min": float(factors.min(initial=has_untouched)),
                "factor_max": float(factors.max(initial=has_untouched)),
            }
        )

    def state_snapshot(self):
        return {
            "time_s": self.time_s,
            "voltage_mV": self._v.copy(),
            "synaptic_mV": self._g.copy(),
            "refractory_s": np.full(len(self._v), REFRACTORY_STEPS * self.dt_s),
        }
