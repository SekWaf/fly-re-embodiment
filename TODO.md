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
  - [x] Sight (compound eyes, 10,582 photoreceptors) and taste (sugar/water GRNs, MN9 readout) added to the food scene; touch and other senses not connectable in this world/dataset.
  - [x] Weaker odor (2–20 Hz) on the balanced brain: no side signal; relay neurons switch fully on at the weakest odor (docs/FOOD_SEEKING.md).
  - [x] Relay calibration diagnostics: the antennal lobe switches fully on because of its internal excitatory feedback; with a realistic relay the odor no longer reaches DNa01/DNa02 (docs/FOOD_SEEKING.md).
  - [x] Eon Systems-style scene (smell cloud, dust, taste): grooming and eating work; brain smell steering reached the food in 2 of 34 runs (docs/FOOD_SEEKING.md).
  - [x] Behaviour path: wind, odor plume and the Álvarez-Salvado et al. 2018 walking model steer; the whole brain senses, grooms and eats (5 of 16 body-only and 2 of 8 whole-brain runs ate; docs/FOOD_SEEKING.md).
  - [ ] Neural steering by smell (brain path: grounded antennal-lobe feedback); see docs/FOOD_SEEKING.md next steps.
    - 2026-11-25: side chain traced (receptors → CB0683/M_l2PNl20 → SIP022 → AOTU019 → DNa02); smaller differences, lifted steering neurons and closed-loop brain steering in the plume all failed (1 of 8 vs 0 of 8 control). See "Brain steering, continued" in docs/FOOD_SEEKING.md.
    - [x] Wind sensed by the antennae (Johnston's organ zones C/E) into the brain: short trials (runs/side-wind) and closed loop (runs/brain-windsense, 1 of 8 ate; pre-set test not met).
    - [x] Fresh-seed wind runs (runs/brain-windsense-fresh: 0 of 8 ate, pre-set test not met) and readout lean correction (runs/brain-windsense-lean) recorded. New batches use fresh seeds.
    - [x] Diagnostics 2026-11-26: the brain resolves a 4% smell side (runs/side-gain-noise); the relay dilution is not the block (runs/relay-diagnostic); the real left lean (+9.7 Hz) comes mostly from one-sided connections (runs/lean-onesided).
    - [x] Closed loop with one-sided connections removed, real vs swapped antennae, 32 pairs (runs/onesided-closed): pre-set test not met (18 of 32, p = 0.15); closest approach and meals lean the right way, uncorrected.
    - [x] Sight + smell (owner 2026-11-26), short tests done; closed loop not run (sight does not reach the steering neurons): the 3-band eye encoder carries no food side; short test whether a one-eye brightness difference reaches the steering neurons (runs/sight-side, rerun on the fast engine).
      - Per-ommatidium eye map built (configs/circuits/eye_map_v783.json, scripts/build_eye_map.py, `watch_fly.py --eye-map`); untested on behaviour.
      - Photoreceptor sign is wrong in the model (checked 2026-11-26, scratchpad photoreceptor_sign.py): real R1-8 release histamine, which opens a chloride channel (ort/hclA) and hyperpolarises the lamina monopolar cells (Hardie 1989; Gengs et al. 2002). The FlyWire transmitter classifier (Eckstein et al. 2024) knows only ACh, GABA, Glu, DA, 5-HT, OA, so most R cells got "acetylcholine": in the simulated brain 81% of R1-6, 32% of R7 and 68% of R8 output synapses are excitatory (L1, L2, L3, Lai, Dm9 the main targets). Making them inhibitory alone would silence the eye, because in this model the lamina cells sit silent at rest (real ones are graded and depolarise when light dims). A faithful eye needs both the sign and a resting activity or graded stage. First version: `senses.py` lamina encoder (photoreceptors silent, L1-L3 driven around 30 Hz, faster for darker spots); short tests runs/sight-lamina and runs/sight-side (pre-registered): no effect at all on the steering neurons or anywhere outside the optic lobes; the signal dies two synapses in (L1-L3 -> Tm1/Tm2), T4/T5 and all visual projection neurons silent. The spiking model cannot carry the graded optic-lobe circuits.
    - [x] Faster simulator: brain/fast.py (`--engine fast`), matches Brian2 spike for spike on a test network and statistically on the whole brain (runs/fast-engine-check, all pre-set criteria met), about 4.5x faster.
    - [ ] Replicate "the body turns toward the side smelled more" (Fable's after-the-fact finding on onesided-closed, 25 of 32 pairs): runs/turn-replicate, 64 runs on fresh seeds 112-143, fast engine, running.
    - [ ] New order (owner 2026-11-26 22:22, from the Fable review in the research doc): stage 0 first.
      - [x] Direct-activation chain tests (runs/chain-tests): escape, PFL3 -> DNa02 (correct sides), vinegar -> FB5AB, sugar -> MN9, grooming carry; hDeltaC -> PFL3/PFL2 and wind -> PFN do not; the edited model loses vinegar -> FB5AB.
      - [x] Steady vs random DN drive (runs/steer-snr): rule not met (noise -19%, bar -30%); counting four neurons in 20 ms is the floor.
      - [x] Background-activity regime (runs/bg-regime): not adopted (Mi1 inhibition shows; no compass persistence; LC4 -> giant fiber lost). Owner decides.
      - [x] Goal + compass conjunction (runs/cx-conjunction): PFL3 stays silent; needs heading-grouped EPG.
      - [ ] Owner decisions (research doc): background regime; drop the antennal-lobe edits for navigation tests; next direction (feeding/stop to the brain; heading-grouped compass test; wind-only closed loop).
      - [x] Open-loop wind x odor census of descending neurons (runs/dn-census): 25 types odor-gated (1 by chance); DNa02 leans upwind by 5-6 Hz with or without odor.
      - [x] Turn-toward-stronger-antenna replication (runs/turn-replicate): not replicated (16 of 32, p = 0.15).
      - [x] Fly benchmark: Gaudry 2013 stimulated ONE antenna; its 5% is the brain-side input asymmetry (full text checked).
      - [ ] Then: feeding/stop with bitter, sugar+bitter, no-contact controls; open-loop wind x odor census of all descending neurons; central-complex checks; vision last.
    - [ ] Owner decision: keep "one-sided connections removed" in the brain model?
    - [x] Viewer (2026-11-27): eye pictures above the head with arrows, live whole-brain picture (`brain_activity.npz`), `--eye-lamina` sight in the walking run, save-and-continue (`checkpoint.pkl`, `--continue RUN --duration N`; exact, checked with and without sight). Video docs/results/2026-11-27-fly-sight-brain-30s.mp4 (seed 134, sight on: no food found, closest 7.4 mm; without sight the same seed ate food 1 at 5 s). Continue it from runs/watch-food-brain-seed134-variant-alcut-vinegar6-plume-dn400-twosided-fast-dustboth-allsenses-lamina-20261127T205820Z (identical rerun with a save point).
    - [x] Why the fly misses food (post-hoc, 2026-11-27, docs/results/2026-11-27-why-fly-misses-food.png; seed-134 30 s no-sight run): (1) the antennae smell anything only 40% of the seeking time (sight run 10%); outside the plume there is no direction cue, and there is no wind sense in this setup; (2) at 13.7 s the left middle foot stepped 0.15 mm from food 2's centre (radius 0.8 mm) while the head was 1.67 mm away; eating needs the head within 1.3 mm, legs cannot taste, and walking speed never slows near food; (3) smell left-right input vs steering-neuron left-right difference: r = -0.06 (sight run -0.02) at lags 0-200 ms; steering difference swings about +/-72 Hz per 20 ms from the four DNs (runs/steer-snr) and the controlled real-vs-swapped test was 16 of 32 (runs/turn-replicate). Turn-toward-food 74% vs 47% time-shifted chance in this run, but the food was on the left in every smelling window, so it cannot be told apart from "smell makes it turn left".
    - [x] Foot taste (owner 2026-11-27 "先试一下加上脚味觉跑一次同样测试"): `--leg-taste` (feet on food drive LgAG1-9 of that side and start eating, a labelled stand-in for the nerve cord; runs/leg-taste-screen: LgAG -> MN9 = 0 Hz). Seed 134, 30 s: ate food 1 at 4.9 s by a foot, no more food after (paths differ from the run without it after food 1). Video docs/results/2026-11-27-fly-foot-taste-30s.mp4 (not in git).
    - [x] Synapse fatigue (runs/al-depression): measured ORN depression + 8 Hz resting ORN firing does not stop the source lobe igniting (relay 177-231 Hz at rest); the cut lobe + 8 Hz passes all four relay checks (docs/FOOD_SEEKING.md step 18).
    - [x] Resting ORN firing in the walking fly (runs/spont-closed, 8 seeds): primary not met (link r 0.076 < 0.10, higher in 6/8); food 1 eaten 5/8 vs 1/8 (secondary). docs/results/2026-11-27-resting-smell-paths.png.
    - [x] Confirm on 16 fresh seeds (runs/spont-confirm): NOT met, food 1 eaten 0/16 vs 1/16; the 5/8 was chance.
    - [ ] Full plan (owner 2026-11-27 23:49 "开始，用默认": all stages, parallel helpers; defaults: no background activity, navigation tests without the two antennal-lobe edits, keep one-sided removal, no BANC): closed loop rebuilt from parts (pipeline.py, parts.py, loop_parity.py, slots.py); Track A navigation centre, B stop/feeding/speed, C vision via FlyVis, D watchable video with a smart camera (owner 2026-11-28 00:03); then stage 4 (remove hand-made adjustments) and an independent review.
    - [x] Eating decided by the brain (2026-11-28, docs/FOOD_SEEKING.md step 19): first loop test NOT met (fly walks over food in 0.1 s); the brain needs ~0.24 s of sugar (runs/feed-timing); with a leg-sugar brake stand-in, replication MET: sugar eaten 11/11 contact runs, bitter 0/11, plain 0/11 (runs/feed-brake2).
    - [x] Navigation centre (docs/tracks/nav.md) and FlyVis eyes (docs/tracks/vision.md): all pre-registered tests failed; causes found (silent-at-rest neurons; vision rate-map rest per type, fixed; giant fiber now answers sudden dark disks, not looming).
    - [x] Compass steering in the walking fly (`navigation_cx`, runs/nav-flip, runs/nav-plume): NOT met; better upwind pointing also without PFL3, no food reached. Next: graded smell signal instead of the all-or-nothing gate; longer plume; progress measure that does not punish passing food.
    - [ ] The plan is the owner's research document 果蝇的感官、大脑与行为：调研与模拟方案 (https://claude.ai/artifact/SVziZKvsAjjdti9AuCCpxn), sections 第 1–3 阶段结果 and 下一步 (2026-11-28); no separate plan files.
    - [ ] Owner decision: resting activity for central-complex neurons (conflicts with the no-background default).
    - [ ] Sugar mixed with bitter in the loop; a looming test whose stimuli all start from the same small disk; why LPLC2 stays silent.
    - [ ] Fair sight test: several seeds, sight on vs off (proposed to the owner 2026-11-27; a body with eyes moves 0.3 um differently from the first step, so single runs cannot separate sight from chance).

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
