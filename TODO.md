# Fly re-embodiment — execution ledger

The initial implementation is authorized by the project brief. Work is staged by
evidence, not by the number of interfaces present. No RL policy is used.

## M0 — audit and architecture
- [x] Inspect empty Git workspace and local machine: macOS arm64, 24 GiB RAM, no CUDA.
- [x] Inspect current FlyGym API: 2.1.0 requires Python >=3.12; use 3.12.13.
- [x] Audit Eon, BANC, primary circuit papers, licenses, source IDs and dataset provenance.
- [x] Write ARCHITECTURE.md and dependency lock with verified upstream versions.

## M1 — simulated fly
- [x] Reuse FlyGym 2.x turning/hybrid locomotion controller and body.
- [x] Run walking and turning with position/yaw/stability metrics.
- [x] Record video and time-series; run headless integration tests locally on macOS.
- [ ] Execute Ubuntu CI/EGL and RTX 5090 benchmarks on that actual environment.

## M2 — biological dynamics
- [x] Download pinned real connectivity outside Git, retain source IDs/checksums.
- [x] Adapt canonical Eon/Shiu LIF equations through stateful Brian2 runtime.
- [x] Test chunked state, reset/RNG, silencing, unknown-ID rejection and control shuffling.
- [x] Run real sensory stimulation on the full brain and extracted circuit; measure activity/throughput.
- [x] Independently audit all root/index/signed-count rows and canonical deterministic state parity.
- [ ] Validate stochastic cross-backend parity and an accelerated persistent GPU backend.

## M3 — brain/body loop
- [x] Explicit replaceable brain, sensory, decoder, controller, body, physics, hardware contracts.
- [x] Preserve brain state and synchronize biological/physics simulation clocks with a one-window delay.
- [x] Demonstrate actual neural activity drives a documented hand-designed foreleg proxy.
- [x] Body-dependent geometric antenna sensor changes encoded neural input.
- [x] Reject unavailable connectome mode; no baseline fallback.
- [ ] Verified touch-withdrawal pathway and neural DNa01/DNa02/oDN1 locomotion.
- [x] Full 138,639-neuron brain coupled to the same body/probe/foreleg interface.
- [ ] Natural grooming kinematics and food-seeking.
  - [x] Hand-made odor-steering food-search baseline and 3D viewer; see docs/FOOD_SEEKING.md.
  - [x] Whole-brain odor test: vinegar ORNs reach DNa01/DNa02 but odor side is not encoded; fixed left lean traced to wiring asymmetry; balanced and +40% ipsilateral variants recorded.
  - [ ] Neural food seeking: unsaturated odor drive on the balanced brain, second connectome (BANC), complete closed-loop runs.

## M4 — controlled comparisons
- [x] Paired real/baseline/shuffled/silenced/no-neural-input trials with fixed input; shared decoder for neural modes.
- [x] Save raw traces, seeds, configuration, source/data hashes, latency and engineering behavior metrics.
- [x] Document pilot evidence separately from statistical/biological validation.
- [x] Repeat all five comparison conditions on the full brain (one seed per condition).
- [ ] Expand null ensemble to multiple shuffled graphs, circuit sizes and stimulus rates; predeclare meaningful biological endpoints.

## M5 — physical preparation
- [x] SL0-P1 PETG printed root, modular feet, split columns and rigid cap; oriented STL/STEP and colleague print package.
- [ ] Print P1 fit coupons; verify support removal, fastener fit, root clearance and stiffness before suspended movement.
- [x] Simulated 18-DOF transport with nominal joint limits/calibration, watchdog and E-stop tests.
- [x] Preliminary mechanical dimensions, kinematics, power budget, BOM, wiring and assembly plan.
- [x] SL0-R1 single-leg and structural bench CAD, STEP/STL, review drawings and explicit actuator selection.
- [x] Static load estimates, 11-pose CAD interference audit, mounting geometry checks and staged procurement/test documentation.
- [ ] Physical fit coupons, purchased parts, structural/thermal measurements, MCU firmware and electrical assembly acceptance.
- [ ] Whole-body actuator sizing and CAD after measured single-leg performance.

## Verification and release preparation
- [x] Document Windows + SOLIDWORKS workflow and define Windows CAD CI; see Actions for execution status.
- [x] Native Windows neural/physics: tests, M1–M4 and parity reproduced with identical results (docs/WINDOWS.md); Windows CI job added.
- [x] Run full test suite (49 passed, 19 subtests), Ruff and inspect annotated videos/plots.
- [x] Independent scientific and software review; repair completion marker, source fingerprint and plot timing findings.
- [x] README with exact commands, measured results, limitations and next milestone.

## Design decisions
- Use the current FlyGym body/controller rather than create new biomechanics.
- CPU Brian2 runtime is the initial stateful reference; CUDA is a separately validated future adapter.
- Physical hardware is simulated only. No devices are activated.
- A genuine extracted subgraph is permitted only with original IDs/edges and an explicit boundary caveat.
- Preserve this new repository in place; no shared checkout exists to isolate and no commits are made implicitly.
