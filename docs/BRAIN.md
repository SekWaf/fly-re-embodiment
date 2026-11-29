# Stateful connectome brain adapter

`FlyWireBrain` delegates neural integration to **Brian2 2.10.1 runtime mode**. It
loads actual weighted FlyWire v783 connectivity, keeps one `Network` alive, and
advances that same network across body-control windows. It is not a custom neural
simulator and does not fabricate neurons when data or identifiers are missing.

## Provenance and data

The inspected upstream is [Eon fly-brain](https://github.com/eonsystemspbc/fly-brain/tree/a3db62f9436074e485c0278290c2164ed6150808),
commit `a3db62f9436074e485c0278290c2164ed6150808`. Its repository license is
GPL-2.0-or-later; its `code/paper-phil-drosophila` materials retain the original
MIT license. Our project is GPL-3.0-or-later. The model equations and parameters
are from Shiu et al., [Nature 2024](https://doi.org/10.1038/s41586-024-07763-9).
Model code licensing does not replace the underlying FlyWire dataset's citation
and reuse terms.

The pinned files contain **138,639 neurons and 15,091,983 directed weighted
connection rows** (connection rows are not individual anatomical synapses).
The upstream README's approximately 5M figure does not describe this actual file.

| File | Bytes | SHA256 |
|---|---:|---|
| `2025_Completeness_783.csv` | 3,465,987 | `52b0ac6094cd32c546f8d4c341e094376f48f4e791f8db9b166de5dff8199ea4` |
| `2025_Connectivity_783.parquet` | 100,804,642 | `efeb23fb99098e9c390f6869969b2a121a2ee92c833cfc45ecb2c1d8e1af0347` |

The connectivity blob Git SHA1 `d386555d1a5f40ebfa1380bcb05b1fab044855fd` was
independently matched against the pinned repository tree. Git HTTPS/SSH cloning
failed on this host, so pinned source files and the API tree were inspected in
`~/.cache/fly-reembodiment/upstream/fly-brain`; this is a source snapshot, not a
successful Git clone. All data and result JSON stay outside Git by default.

```bash
uv run python scripts/fetch_connectome.py
uv run python scripts/brain_controls.py
```

The fetcher downloads immutable commit URLs, verifies fixed SHA256 digests, and
refuses to overwrite an existing mismatched file. The adapter re-verifies hashes
at load time. Tests use explicitly labeled synthetic fixtures with an explicit
`allow_synthetic=True` opt-in; these tests are software evidence only.
The control runner refuses an existing output path; use a fresh `--output` for
each run. It creates an `incomplete` receipt before model construction and marks
it `complete` only when every requested condition/seed finishes. Each result row
records full model metadata after reset and silencing.

## Inspected Eon backends and incremental APIs

The following source audit is against the exact Eon commit above, not a GPU
execution claim. Its [main environment](https://github.com/eonsystemspbc/fly-brain/blob/a3db62f9436074e485c0278290c2164ed6150808/environment.yml)
pins Python `3.10`, NumPy `1.26.4`, Brian2CUDA `1.0a7`, and the PyGeNN `5.4.0`
source archive. `torch` is **unpinned** (CUDA `cu126` package index); Brian2,
pandas, pyarrow and joblib have no direct exact version pin in that YAML. The
README/compatibility check names Brian2 `2.8.0`; that is not an explicit lockfile
pin. The [isolated environment](https://github.com/eonsystemspbc/fly-brain/blob/a3db62f9436074e485c0278290c2164ed6150808/environment-brian2genn.yml)
pins Brian2GeNN `1.7.0` and also lists PyGeNN `5.4.0`, while its runner requires
Brian2 `<2.6` and points to a separate GeNN 4.x installation (default path
`genn-4.9.0`). NEST GPU is an external source build with Eon's custom `user_m1`
files, not a version pinned by either YAML. These are upstream reproducibility
gaps; our local Python/Brian2 versions are separately locked in `uv.lock`.

All paths below are relative to the pinned Eon repository; its runner code uses
GPL-2.0-or-later, with the separately identified MIT paper-code exception above.

| Backend | Actual stimulation and readout API | State versus benchmark lifetime |
|---|---|---|
| Brian2 CPU | `code/run_brian2_cuda.py`: `create_network()`, `add_poisson_inputs()`; fixed-rate `PoissonInput`; `SpikeMonitor.spike_trains()` | `_run_trial_cpu()` creates a fresh runtime network for each parallel trial. Single-trial benchmark uses C++ standalone. Brian2 itself supports incremental `Network.run()`, but this runner exposes no sensory-update session. |
| Brian2CUDA | Same module and network builder; `set_device('cuda_standalone')`, spike monitor export | `_run_standalone_benchmark()` builds once, then launches independent `device.run()` trials. It does not preserve a live closed-loop session across benchmark calls. |
| PyTorch CPU/CUDA | `code/run_pytorch.py`: `TorchModel.forward(rates, conductance, delay_buffer, spikes, v, refrac, generator=None)` returns those five updated state tensors; runner collects `spikes` each timestep | **Reusable one-step core exists**: a caller can retain all returned tensors/RNG and change `rates`. `run_single_benchmark()` instead creates a model, calls `state_init()`, and uses a fixed rate tensor per batched run. Excited-neuron refractory configuration is fixed at construction. |
| NEST GPU | `code/run_nestgpu.py`: `_run_worker_trial()` creates `poisson_generator`, sets `rate` with `SetStatus`, reads `GetRecSpikeTimes()` | Native state persists through chunked `Simulate()` calls inside one worker. `_run_all_trials()` starts a fresh subprocess per independent trial; no input-update callback/session is exposed. |
| Direct GeNN CUDA | `code/run_genn.py`: `_build_model()` constructs the Poisson `Rate` source and sparse connections; `step_time()`, `pull_recording_buffers_from_device()`, `spike_recording_data` | Device state persists across steps/recording chunks within a run. `run_single_benchmark()` builds/loads a new model with fixed inputs and unloads it afterward; it exposes no sensory-update facade. |
| Brian2GeNN CUDA | `code/run_brian2_genn.py`: `_create_network()` creates fixed-rate `PoissonInput`; `_build_network()` runs the standalone device and extracts `SpikeMonitor` output | `run_single_benchmark()` rebuilds for every independent trial with a per-trial seed; no retained incremental sensory session. |

The shared `main.py` → `code/benchmark.py` entry point dispatches experiment
dictionaries (`neu_exc`, `neu_exc2`, `neu_slnc`, `stim_rate`) to batch runners and
writes spike parquet files. Support is not uniform: the inspected PyTorch runner
only consumes `neu_exc`/`stim_rate`, not `neu_exc2` or `neu_slnc`. None of these
benchmark wrappers provides the complete ID-addressed, persistent
`step(duration, rates)`/silencing/readout contract implemented here. The reason
for selecting Brian2 runtime is its canonical equations and native state/queue
handling, not a claim that the upstream PyTorch model lacks state.

## API and state

```python
import json
from pathlib import Path
from fly_reembodiment.brain import FlyWireBrain

recipe = json.loads(Path("configs/circuits/grooming_ce_v783.json").read_text())
brain = FlyWireBrain(
    Path.home() / ".cache/fly-reembodiment/data/flywire-v783",
    readout_ids=recipe["readout_ids"],
    neuron_ids=recipe["neuron_ids"],
    seed=42,
)
rates = brain.step(0.02, dict.fromkeys(recipe["input_ids"], 200.0))
counts = brain.last_spike_counts  # this window, selected IDs only
brain.silence(["720575940630907434"])
brain.step(0.02, {})
brain.reset(seed=42)  # clears time, state, pending spikes, silencing, and counts
```

IDs must be strings. Missing stimulus, readout, subset, or silencing IDs raise an
error. The 0.1 ms clock is private to the network; window duration must be an
integer multiple of it. `step` reports spike count divided by the window in
seconds, so rates from a 20 ms window are quantized in 50 Hz increments. It does
not reset neural state or average across earlier windows. A stimulus omitted in
the next call is turned off, while recurrent activity and delayed events persist.
`state_snapshot()` exposes copies of voltage and synaptic state for diagnostics.

Brian2 retains voltage, synaptic current, refractory state and delay queues.
Device RNG state is saved per adapter and restored around each call under a lock;
interleaved independent adapters do not consume each other's random streams.
`reset(seed)` restores the originally stored network and starts that seed anew.
This provides in-process determinism for the pinned runtime, not bitwise
equivalence across different Brian2 versions or platforms.

## Fidelity boundaries

The canonical dynamics use resting/reset voltage −52 mV, threshold −45 mV,
20 ms membrane time constant, 5 ms synaptic decay, 2.2 ms refractory period,
1.8 ms recurrent delay, and 0.275 mV per signed anatomical synapse count.
Brian2's `linear` method solves the linear subthreshold equations; both voltage
and synaptic state pause during refractoriness, as in upstream.

The signs are inherited from Eon's `Excitatory` column, not reclassified from
today's transmitter annotation. A direct join found that some signs disagree
with a simple current-transmitter rule; see the [measured sign table](../data/README.md#synaptic-signs-are-inherited-model-data).
This unresolved source/preprocessing difference is preserved, not silently fixed.

The upstream benchmark's `PoissonInput` has fixed rates. The adapter uses a
Brian2 `PoissonGroup` and one-to-one synapses to support changing rates between
steps. Each event adds the same 68.75 mV voltage drive in the synapses schedule.
This is an independent Bernoulli approximation with probability `rate * dt`, as
used by upstream, not a model of an antenna or mechanoreceptor. Input rates must
be 0–10,000 Hz. Positively driven neurons have refractory duration zero; it returns
to 2.2 ms when that neuron's drive stops. Random sequences differ from upstream's
per-neuron fixed-input construction, so identical seeds are not claimed to give
identical benchmark spike trains. The unused upstream reset temporary `w=0` is
omitted; the neuron has only voltage and synaptic state to reset.

Silencing explicitly suppresses threshold crossings, clears voltage/current, and
zeros all incoming and outgoing edge weights. This is stronger than Eon's actual
helper, which zeros outgoing edges only, despite its README describing incident
edges. `reset` removes the intervention. No neuromodulation, plasticity, sensory
transduction, muscle activation, ventral nerve cord, or learned body decoder is
provided by this adapter.

## Real extracted grooming circuit and controls

`configs/circuits/grooming_ce_v783.json` pins the exact neuron list, source
notebook, annotation release, readout labels, and exclusion record. Its 69
left-side JON CE roots are the 70 Shiu notebook roots intersected with v783.
Historical root `720575940626307902` is absent and explicitly excluded; no
replacement is guessed. All retained IDs were checked against v783 annotations.

Extraction retains the 69 input neurons, seven declared outputs, and every
neuron that lies on a directed two-edge path from an input to a declared output.
It then retains **all induced edges**, including recurrent and inhibitory edges,
with their original signed weights. Result: **273 neurons, 6,440 edges**. This is
a truncated circuit, not a substitute for the full brain: omitted longer paths
and external inhibition/excitation can change its behavior.

The first measured CPU experiment used 0.5 seconds, 200 Hz per CE input, unchanged
weights, seeds 42/43/44, and these rates:

| Condition | aBN1 left (Hz) | aDN1 right (Hz) | aDN2 right (Hz) |
|---|---|---|---|
| Intact | 70 / 70 / 68 | 26 / 26 / 28 | 32 / 34 / 32 |
| No stimulus | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| aBN1 silenced | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| aDN1 right silenced | 70 / 70 / 72 | 0 / 0 / 0 | 32 / 32 / 34 |
| Shuffled targets, shuffle seed 42 | 70 / 64 / 70 | 0 / 0 / 0 | 0 / 0 / 0 |

The other four declared readouts were zero in these runs. One 0.5-second intact
run took approximately 0.22–0.32 seconds after data/model construction on this
Apple Silicon host; this is neural computation only. The runner records setup,
simulation time and peak process RSS in its output. The default output is
`~/.cache/fly-reembodiment/results/brain_grooming_controls.json`.

The complete 138,639-neuron / 15,091,983-edge brain was also run successfully
with the same 69 inputs at 200 Hz for 0.1 seconds, seed 42. It produced six aBN1
spikes (60 Hz), two aDN1-right spikes (20 Hz), and three aDN2-right spikes (30 Hz).
Setup took 2.325 seconds; the first simulation took 1.529 seconds, or 0.065
simulated seconds per wall second. Peak process RSS was 2,191,327,232 bytes
(2.04 GiB). These timings are a single-run smoke measurement, including first-run
Brian2 preparation; they are not a hardware-independent benchmark.

```bash
uv run python scripts/brain_controls.py --full-brain --duration 0.1 --seeds 42 \
  --conditions intact --output ~/.cache/fly-reembodiment/results/brain_full_smoke.json
```

An independent canonical Brian2 `PoissonInput` reference on the real 273-neuron
circuit matched this adapter's complete voltage/synaptic-state vectors and seven
readout counts exactly for a 20 ms deterministic `p=1` stimulus. This checks the
schedule/equations under that input; stochastic bitwise parity with upstream is
not claimed. The reference evidence is
`~/.cache/fly-reembodiment/data/independent_reference_parity.json`.

The shuffled control permutes postsynaptic target stubs. It preserves each
neuron's incoming/outgoing edge counts, every presynaptic neuron's outgoing
signed-weight multiset, and the global weight distribution. It does **not**
preserve each target's incoming strength, motifs, self-loop count, or uniqueness
of edges. Parallel connections are allowed and remain separate Brian2 synapses.
Only one shuffled topology was measured; three neural seeds do not establish a
distribution over shuffled graphs or statistical significance.

The subsequent full-brain body-loop demonstration uses the same adapter through
`fly-reembodiment experiment --full-brain`. Every source neuron and edge is
loaded; the circuit recipe only supplies stimulus/readout identities. See the
[session results](RESULTS.md) for the measured loop and its manual-motor boundary.

These are real-connectome computational results and causal interventions inside
this specified model. They do not demonstrate a calibrated sensory-to-behavior
mapping, an exact reproduction of the published whole-brain result, natural
behavior recovery, or biological/hardware acceptance.
