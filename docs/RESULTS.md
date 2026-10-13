# Measured session results — 2026-10-12

These are computational pilot results, not biological or hardware acceptance.
Host: Apple Silicon MacBook Air, macOS arm64, 24 GiB RAM, eight logical CPUs;
no CUDA GPU was available. Python 3.12.13, FlyGym 2.1.0, MuJoCo 3.9.0,
Brian2 2.10.1. The machine also ran ordinary desktop activity; timings are
single-session measurements, not controlled hardware benchmarks.

The compact [evidence snapshot](results/2026-10-12.json) preserves measured values
and original receipt SHA256 hashes. Public copies normalize machine-specific
paths; the publication metadata distinguishes normalized records from original
receipt bytes. Full traces/videos stay in Git-ignored `runs/`.
Run [the README commands](../README.md#reproduce) to obtain a fresh result set.

All `runs/` links below identify local experiment outputs and are not files hosted
by the public repository. Reproduction creates new run directories; these links
document the original session. The historical source archive also normalizes
paths in its embedded receipt; source/configuration bytes remain unchanged.

## M1 — genuine physics baseline

[`runs/validated-m1`](../runs/validated-m1/manifest.json): two simulated seconds,
first symmetric walking and then opposite turning commands. The existing
FlyGym hybrid controller produces joint targets. No neural simulation is involved.

- Thorax displacement: `(17.056, -7.087, -0.054)` mm.
- All sampled postures upright (`cos(tilt)>0.5`); this is a limited stability metric.
- Heading changes sign across opposite steering phases; net final heading change
  is only 0.067 rad because the two turns partly cancel.
- Loop including rendering: 8.405 s; **0.238× real time**. Setup: 0.673 s.
- Earlier no-video run: 7.002 s for two simulated seconds, **0.286×**.
- [Annotated video](../runs/validated-m1/body.mp4),
  [diagnostics](../runs/validated-m1/diagnostics.png).

These timings include Python controller/observation overhead. They must not be
confused with upstream MuJoCo-only or GPU throughput figures.

## M2 — real connectivity

All **138,639 neurons and 15,091,983 directed weighted rows** of the pinned Eon
FlyWire v783 matrix loaded and ran. For 0.1 s, seed 42, driving 69 verified JON CE
inputs at 200 Hz each produced:

| Readout | Spikes | Rate |
|---|---:|---:|
| aBN1 left | 6 | 60 Hz |
| aDN1 right | 2 | 20 Hz |
| aDN2 right | 3 | 30 Hz |
| Other four selected readouts | 0 | 0 Hz |

Latest full-brain receipt: [`runs/m2-fullbrain.json`](../runs/m2-fullbrain.json).
Setup 2.047 s; first 0.1 s neural run took 1.422 s (**0.0703× real time**),
including first-run Brian2 preparation. Peak process RSS: 1,762,787,328 bytes,
about **1.64 GiB**. The earlier agent measurement was 2.04 GiB and 0.065×;
process allocation history and timing conditions differed. Neither is GPU evidence.
The initial full-brain run was neural-only; a later full-brain body loop is
reported separately below.

The truncated real circuit contains 273 neurons and 6,440 original induced
connections. With 0.5 s of CE input, seeds 42/43/44 gave aDN1-right rates
**26/26/28 Hz**. No stimulus, aBN1 silencing and the fixed shuffled graph each
gave zero aDN1-right spikes. Direct aDN1 silencing removed its spikes while aBN1
and aDN2 remained active. [All neural trial receipts](../runs/m2-small-controls.json).
Warm intact neural execution took 0.220–0.227 s for 0.5 s simulated, approximately
**2.21–2.27×**; the first run took 0.455 s. This is a small isolated neural batch,
not 50 Hz brain-body co-simulation.

The [independent parity receipt](../runs/parity.json) records zero root/index or
signed-count mismatches across all 15,091,983 source rows. A canonical Brian2
reference independently built from root endpoints matched all voltages,
synaptic states, refractory values and selected counts on the real small graph.
Its deterministic 10,000 Hz input was a numerical test only. Random-input,
cross-backend and whole-brain parity remain unestablished.

## M3 — real neural output changes the body

[`runs/validated-m3`](../runs/validated-m3/manifest.json) uses an enabled geometric
probe near the left antenna from 0.1–0.6 s. The probe computes intensity from the
actual moving antenna position, then manually maps that intensity to CE drive.
JON input propagates through the real graph; the decoder only sees aDN1 rates.
The primitive cannot directly read touch.

- aBN1: 33 spikes; aDN1-right: 12 spikes; aDN2-right: 15 spikes over 0.8 s.
- First applied foreleg command: 60 ms after probe onset, with 20 ms timing resolution.
- Foreleg joint excursion: 0.291 rad; all sampled postures upright.
- Body-dependent input changes from 1.0 to roughly 0.9 as the body moves.
- 0.8 s simulated in 3.294 s including rendering: **0.243× real time**.
- [Annotated video](../runs/validated-m3/body.mp4),
  [neural/sensor/motor diagnostics](../runs/validated-m3/diagnostics.png),
  [raw trace](../runs/validated-m3/trace.jsonl).

This is a deliberately modest causal interface demonstration. The movement is
a hand-written 4 Hz foreleg pitch exercise, not verified antenna contact or a
natural grooming sequence. The sensor is a geometric proxy, not a MuJoCo
contact-force measurement. There is no locomotion drive in this experiment.

### Full-brain co-simulation extension

[`runs/fullbrain-m3`](../runs/fullbrain-m3/manifest.json) repeats the same body,
probe, decoder and primitive with **all 138,639 neurons and 15,091,983 connection
rows**, not the extracted subset. The backend receipt has `induced_subgraph=false`;
the retained circuit recipe only identifies input and readout populations.

- 0.8 s simulated in **15.180 s** including rendering: **0.0527× real time**.
- Setup: 2.743 s; neural-window computation: 13.596 s; body/rendering: 1.575 s.
- aBN1: 31 spikes; aDN1-right: 11; aDN2-right: 15; oDN1-left: 1.
- First applied foreleg command: 60 ms after probe onset, at 20 ms resolution.
- Foreleg excursion: 0.291 rad; sampled upright fraction: 1.0.
- [Full-brain annotated video](../runs/fullbrain-m3/body.mp4) and
  [diagnostics](../runs/fullbrain-m3/diagnostics.png).

The isolated oDN1 spike was recorded but does not control this primitive; it is
not evidence of neural walking. Full-brain computation and body feedback now run
in one loop, but motor generation and sensory encoding remain artificial, and
the loop is approximately nineteen times slower than real time on this CPU.

## M4 — identical-input controls

Each trial lasts 0.8 s with the same replay pulse from 0.1–0.6 s and the same
200 Hz input gain. Neural seeds are 0/1/2. The neural modes share the decoder,
primitive, dt, graph node order and stimulus RNG policy. One shuffled topology
(seed 42) is used. Silencing targets aBN1 `720575940630907434`.

| Condition | Trials selecting the foreleg primitive | aDN1-right spike counts | Applied response latency |
|---|---:|---|---|
| A: real connectome | 3/3 | 15 / 14 / 13 | 60 / 60 / 60 ms |
| B: handwritten baseline | 3/3 | no brain | 20 / 20 / 20 ms |
| C: shuffled targets | 0/3 | 0 / 0 / 0 | no response |
| D: real graph, aBN1 silenced | 0/3 | 0 / 0 / 0 | no response |
| Sham: real graph, zero neural input | 0/3 | 0 / 0 / 0 | no response |

All body postures remained upright at the sampled points. Foreleg excursion in
the intact trials was 0.278–0.330 rad, versus approximately 0.00071 rad of passive
settling in null conditions. Intact no-video co-simulation was **0.320–0.333×**
real time. [All trial results](../runs/validated-m4/summary.json).

The baseline is faster by construction and is not a claim of recovered biology.
The endpoint is **engineered action selection**, not biological grooming success.
The three input RNG seeds are not independent shuffled-network replicates. There
are no significance tests or broad claims that biological wiring outperforms a
fair family of nonbiological networks. Because the subgraph was selected using
paths to these outputs, its response is not an unbiased whole-brain discovery.

The [full-brain control extension](../runs/fullbrain-m4/summary.json) repeats
all five conditions using seed 0 and every source neuron/edge. Intact full-brain
replay produced 14 aDN1-right spikes and selected the foreleg primitive after
60 ms. The baseline selected after 20 ms. The shuffled, aBN1-silenced and sham
full-brain conditions produced zero aDN1-right spikes and no selected movement.
No-video full-brain neural co-simulation ran at 0.0528–0.0574× real time. This is
one run per condition, and does not increase the three-seed circuit pilot into
a replicated full-brain study.

## Verification and review

- `uv run --frozen pytest -q`: **49 passed, 19 subtests passed**.
- 25 warnings are Brian2/Pyparsing's upstream deprecated `parseAll` argument;
  none are ignored test failures.
- `uv run --frozen ruff check src tests scripts`: passed.
- `uv build`: source distribution and wheel built successfully.
- Videos decoded and representative frames inspected; plotted sensor/command
  times use interval starts and neural rates use window ends.
- Independent review found and fixed premature completion markers, missing
  source fingerprints and misaligned diagnostic time axes.
- The final full-brain body run's source fingerprint matches the current code.
  The earlier validated small-circuit runs match every source/config hash in
  [the preserved reference source archive](results/source-small-circuit-reference.tar.gz),
  created before adding the full-brain CLI option. Earlier exploratory `m1-baseline`/`m3-connectome-probe` and
  `m4-paired` directories predate some recording improvements and remain preserved.
- At the time of these 2026-10-12 experiments, the Ubuntu workflow had not run
  remotely. Current Ubuntu and Windows CAD checks are reported in
  [GitHub Actions](https://github.com/SekWaf/fly-re-embodiment/actions).
  CPU CI does not establish RTX 5090 performance or physical acceptance.

## Remaining engineering work

The next concrete milestone is a **persistent accelerated brain adapter on the
actual Ubuntu/RTX 5090 host**, accepted by split/continuous state, delay/refractory
and intervention tests plus rate-distribution comparison against Brian2. Then
measure full-brain closed-loop throughput on that GPU with the same causal timing contract.

In parallel, expand the shuffle ensemble and stimulus/circuit-size sensitivity
analysis before making a scientific connectivity claim. Establish a verified
touch-withdrawal pathway and DNa01/DNa02/oDN1 locomotion experiment. BANC motor
circuits, calibrated sensory transduction, natural grooming trajectories,
food-seeking and physical robot manufacturing/firmware remain outstanding.
Also audit inherited synaptic-sign provenance against annotation revisions;
the supplied signs are not identical to a simple rule applied to today's `top_nt`.
