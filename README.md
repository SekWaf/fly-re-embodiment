# Fly re-embodiment

A reproducible research prototype connecting real Drosophila connectivity to a
simulated body. **No learned imitation policy or reinforcement learning is used.**
Neural dynamics run in Brian2; body physics runs in MuJoCo through FlyGym 2.1.0.

The current result is deliberately narrow: actual mechanosensory-network spikes
select an engineered foreleg movement. It is not a reconstructed natural grooming
motor program, a demonstrated touch-withdrawal reflex, or an autonomous robot fly.

## Windows + SOLIDWORKS mechanical development

新增 **[SL0-P1 全打印结构单腿样机](hardware/single_leg_v0/PRINTED_PROTOTYPE.md)**：
使用 PETG，含分段立柱、模块脚座、加筋根支座、打印方向和数量清单。
[下载给打印同事的 ZIP](hardware/single_leg_v0/generated/printed/SL0-P1_PETG_print_package.zip)。
该版用于试配和悬空运动调试，尚未实物验收；SL0-R1 铝台架仍保留。

机械开发采用 **Windows + SOLIDWORKS**。从 [Windows 开发指南](docs/WINDOWS_SOLIDWORKS.md)
开始：克隆仓库，在独立 CadQuery 环境中恢复单腿/台架 STEP，再导入 SOLIDWORKS。
自制零件 STEP/STL 已包含在仓库；原厂参考 CAD 和含其几何的完整装配需要按固定
SHA256 下载后本地生成。当前没有原生 `.SLDPRT` / `.SLDASM`，也没有实物验收结果。

Neural/physics development runs on Ubuntu ([workflow](docs/UBUNTU.md)), macOS, and
natively on Windows ([Windows guide](docs/WINDOWS.md)). The Windows results match the
macOS reference. Windows CI runs the test suite; the CAD job checks generation and
geometry but does not run SOLIDWORKS or certify physical fit. WSL2 is untested.

## What runs now

| Milestone | Executable evidence | Remaining boundary |
|---|---|---|
| M0 | Version/license/API audit, exact neural ID manifest, architecture | FlyWire source license discrepancy documented; no BANC simulation |
| M1 | NeuroMechFly walks and turns using its existing hybrid/CPG controller; video and traces | Manually scheduled selection, not neural locomotion |
| M2 | Full 138,639-neuron connectome short stimulation; stateful 273-neuron extracted circuit; interventions | CPU reference; no GPU acceptance or full stochastic parity |
| M3 | Extracted circuit and full brain both drive a foreleg proxy; body-dependent geometric tactile input | Manual sensory transduction, rate decoder and trajectories; CPU full-brain loop is slower than real time |
| M4 | Paired intact, baseline, shuffled, silenced and no-neural-input pilot trials | Three seeds on the circuit and one seed on the full brain, one shuffled topology; no statistical or natural-behavior claim |
| M5 | Simulated 18-DOF host protocol; SL0-R1 single-leg STEP/STL, bench design, actuator selection and staged BOM | Prototype CAD only; no purchased hardware, verified firmware or physical acceptance |

## Reproduce

Run from the repository root. Python **3.12.13**, FlyGym **2.1.0**, MuJoCo **3.9.0**,
Brian2 **2.10.1** are the reference versions; `uv.lock` pins all resolved packages.
The local validation host is Apple Silicon macOS with 24 GiB RAM, not an RTX 5090.
See [Ubuntu setup](docs/UBUNTU.md) for headless EGL/OSMesa instructions.

```bash
uv sync --frozen
uv run --frozen pytest -q
uv run --frozen ruff check src tests scripts
uv run --frozen fly-reembodiment doctor

# Use a fresh result root for every reproduction; existing results are protected.
run_dir="runs/reproduce-$(date -u +%Y%m%dT%H%M%SZ)"

# M1: 2 simulated seconds of walking and opposite turns; annotated video.
uv run --frozen fly-reembodiment baseline --output "$run_dir/m1"

# Download ~104 MB from pinned Eon source URLs into ~/.cache/fly-reembodiment/.
# No dataset is added to Git. Fixed checksums are verified on download and load.
uv run --frozen python scripts/fetch_connectome.py

# M2: real extracted circuit, paired stimulus/shuffle/silencing conditions.
uv run --frozen python scripts/brain_controls.py --output "$run_dir/m2-circuit.json"

# M2: full real brain, short CPU smoke run (roughly 2 GiB process peak memory).
uv run --frozen python scripts/brain_controls.py --full-brain --duration 0.1 \
  --seeds 42 --conditions intact --output "$run_dir/m2-fullbrain.json"

# Independently reconstruct the reference from root endpoints; audit all rows.
uv run --frozen python scripts/check_reference_parity.py --verify-data \
  --output "$run_dir/parity.json"

# M3: body-dependent antenna-probe signal → real neurons → manual foreleg proxy.
uv run --frozen fly-reembodiment experiment --input-mode probe --output "$run_dir/m3"

# The SAME interface can execute all 138,639 neurons and 15,091,983 connection rows.
uv run --frozen fly-reembodiment experiment --full-brain --input-mode probe \
  --output "$run_dir/m3-fullbrain"

# M4: identical sensory replay across all five conditions, three neural seeds.
uv run --frozen fly-reembodiment compare --seeds 0 1 2 --output "$run_dir/m4"
# Optional more expensive full-brain controls; one seed is a pilot, not statistics.
uv run --frozen fly-reembodiment compare --full-brain --seeds 0 --output "$run_dir/m4-fullbrain"
```

`--no-video` disables rendering. The generic `experiment` command defaults to
identical **replay** input for controlled comparison; `--input-mode probe` enables
actual body-dependent input. The geometric probe reads the simulated antenna's
position against a fixed world-space point. It is explicitly not a physical
contact-force sensor, measured JON transduction, or dust-removal task.

Each body run contains `manifest.json`, `metrics.json`, raw `trace.jsonl`,
`diagnostics.png`, optional annotated `body.mp4`, and the exact circuit manifest
when neural simulation is used. The manifest identifies mode, parameters, seed,
software versions, source fingerprints, data checksums, timings and completion.
The video plays at 0.2× simulated speed, so 0.8 simulated seconds become 4 seconds
of video. Playback speed is not simulation throughput.

No download, missing ID, unsupported mode or backend error silently becomes a
baseline. Synthetic data exists only in tests with an explicit non-biological label.

## Where biological computation ends

The real v783 matrix contributes every retained connection and signed synapse
count. The persistent LIF network contributes voltage integration, recurrent
propagation, inhibition, delay and refractory dynamics. The circuit contains
69 verified historical JON-CE input roots, aBN1/aDN readouts, and intervening
nodes on two-edge paths: 273 source neurons and all 6,440 induced edges.
This output-conditioned extraction omits external and longer-path input.

Everything below is hand-designed and must remain visible in interpretations:

- Geometric touch intensity → 200 Hz maximum independent Poisson drive.
- Predicted synaptic signs and global 0.275 mV/count gain from the published model.
- aDN1 population-rate filtering (50 ms), threshold (5 Hz), and scale (20 Hz).
- A 4 Hz foreleg pitch exercise; no recovered VNC, muscle or natural grooming kinematics.
- FlyGym's existing CPG/hybrid walking primitive, used only for the baseline demonstration.

The `RateMotorDecoder` provides a tested bilateral interface for future
DNa01/DNa02/oDN1 studies. Their identities and roles are audited, but **neural
walking, touch-triggered withdrawal and food seeking have not been demonstrated**.

The brain and body use a causal sample-and-hold schedule: sense at `t`, integrate
the neural window `[t,t+dt)`, and apply its decoded output over the next body
window `[t+dt,t+2dt)`. The body advances using the previous command while the
current neural window is computed. Default coupling is 20 ms; neural and physics
timesteps are 0.1 ms. Latency is interval-resolved, not precise spike timing.

## Scientific pilot interpretation

The measured neural pilot at 200 Hz input for 0.5 s produced aDN1-right rates of
26/26/28 Hz across seeds 42/43/44. No stimulation, aBN1 silencing and the chosen
shuffled graph produced zero aDN1-right output. Full-brain stimulation for 0.1 s
produced two aDN1-right spikes. See [neural evidence and limitations](docs/BRAIN.md).

The body pilot's `selection_success` only means that a selected foreleg command
occurred while the simulated body stayed upright. It is not grooming efficacy,
biological intelligence, or superior performance to the handwritten baseline.
The baseline predictably activates the same primitive directly from touch.
Shuffling preserves per-node incoming/outgoing edge counts, source outgoing
signed-weight multisets and the global weight distribution. Target incoming
strength, motifs, self-loops and unique-edge count are not preserved. Replication
across many shuffled topologies and stimulus strengths is still required.

## Project map

- [Architecture](ARCHITECTURE.md) and [milestone ledger](TODO.md).
- [Upstream audit](docs/UPSTREAM_AUDIT.md), [circuit identities](docs/CIRCUITS.md),
  [dataset provenance](data/README.md), [brain dynamics](docs/BRAIN.md).
- [Measured session results](docs/RESULTS.md).
- [Food seeking: hand-made baseline and first whole-brain attempt](docs/FOOD_SEEKING.md);
  `scripts/watch_fly.py` shows the touch, walking and food scenes in a 3D window.
- Replay the fixed-heading food-seeking scene with `uv run --frozen python scripts/watch_fly.py --scene brain-foraging`.
  The demo defaults to seed 1610, selected for its verified meal in the [fixed-heading study](docs/tracks/find-food-real-confirm-PLAN.md).
  Use `--seed` to try another encounter and `--preview DIR` to compute and save stills offscreen.
  The [matched benchmark](docs/tracks/brain-food-benchmark.md) defines the tests for reliability from varied headings.
- [Hardware design, BOM, wiring and calibration](docs/HARDWARE.md).
- [Single-leg prototype: CAD, actuator decision, bench and procurement](hardware/single_leg_v0/README.md).
- `src/fly_reembodiment/interfaces.py`: replaceable typed boundaries.
- `brain/`, `control.py`, `physics.py`, `experiment.py`, `hardware.py`: mechanisms.
- `configs/`: explicit experiment and hardware parameters; no hidden policy weights.

## License and attribution

Project code is **GPL-3.0-or-later**. Third-party packages retain their licenses;
connectome data is not relicensed by this repository. There is a documented
disagreement between current FlyWire reuse guidelines and the cited Zenodo
records; do not assume the code license grants data rights. See the audit and
[third-party notices](THIRD_PARTY_NOTICES.md).

Primary foundations: [Shiu et al., Nature 2024](https://doi.org/10.1038/s41586-024-07763-9),
[NeuroMechFly v2, Nature Methods 2024](https://doi.org/10.1038/s41592-024-02497-y),
and [Hampel et al., eLife 2015](https://doi.org/10.7554/eLife.08758).
