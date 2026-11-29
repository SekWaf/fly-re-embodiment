# Fly re-embodiment

## Objective and current implementation strategy

**Purpose (owner, 2026-11-28):** a simulated fly that behaves like a real fruit fly (finding
food, eating) with the real FlyWire brain driving the body; labelled stand-ins are allowed where
the connectome lacks parts. Priority: find what is true in real flies that the simulation fails
to replicate and that makes its behaviour unrealistic, and replicate that first. The plan lives
in the owner's research document (TODO.md links it).

Test whether measured fruit-fly connectivity contributes to sensorimotor
computation. The brain is a stateful dynamical system, never a trained imitation
policy. Behavioral success, biological fidelity and real-time execution are
separate claims with separate evidence.

The initial executable path uses FlyGym 2.1.0's NeuroMechFly model and bundled
hybrid turning controller, plus Brian2 runtime implementing the Eon/Shiu LIF
reference. A compiled standalone neural benchmark cannot simply be relaunched
at every body step: doing so loses voltage, current, refractory, delay and RNG
state. A persistent Brian2 Network supports changing stimulus rates between runs.
GPU backends remain interchangeable but need chunked-state/parity validation.

## Contracts

All elapsed durations are seconds; rates are Hz; neuron identifiers are strings
containing exact source root IDs. FlyGym body coordinates are millimeters;
physical hardware coordinates/joint limits are separately calibrated radians.
No implicit FlyGym-to-servo joint mapping is allowed.

- **BrainBackend:** `step(duration_s, stimulus_rates_hz)` returns selected firing
  rates from that interval; `reset(seed)` starts an independent trial;
  `silence(ids)` applies a documented intervention; metadata records provenance.
- **SensoryEncoder:** observations → identified-neuron stimulation rates.
  Encoding is designed by the researcher; no native fly sensory transduction claim.
- **MotorDecoder:** selected neural rates → behavior and normalized bilateral
  drive. It cannot see sensors; this prevents bypassing neural computation.
- **LocomotionController:** behavior/drive and proprioception → joint action;
  FlyGym's CPG/hybrid controller is explicitly a designed VNC substitute.
- **RobotBody:** observations, apply actions, body state and resources.
- **PhysicsEnvironment:** fixed timestep, physics advance, optional rendering.
- **HardwareInterface:** packet reception, state/watchdog, E-stop and shutdown;
  only its simulated implementation is enabled in this milestone.

## Closed-loop parts (2026-11-28)

The food scene's brain loop (`foraging.run_food_seeking`) is built from parts with fixed
contracts (`pipeline.py`), so each hand-made piece can be replaced by the brain or by a
measured one without touching the loop:

- **Lifecycle**: parts are built from the configuration alone, so the brain is built
  recording every readout's neurons (checked at startup); `attach(brain, body)` finishes
  them; `reset()` on each new food; `close()` at the end, also on errors. Parts are pickled
  into save points (a part holding a process drops it in `__getstate__`). Extra parts plug
  in without editing the loop: `extra_parts = ["fly_reembodiment.module:factory"]`.
- **Sense** (`parts.py`): `stimulus(StepContext) -> {neuron ID: Hz}` from what the body
  senses (odor at each antenna, eyes, feet on food, wind, dust). Senses never move the body.
  Their rates are merged (highest rate wins; smell must be the only input to its neurons).
- **Brain**: one `step(dt, rates)` per 20 ms with the merged rates, also while eating.
- **Ascending-state sense** (`ascending.py`, opt-in via `extra_parts` plus `ascending_state`, docs/tracks/ascending.md):
  walking, resting, turning and proboscis state of the body to ascending-neuron groups (matched by neuropil name only).
- **Readout**: `read(rates, ReadoutContext) -> signals` ("turn", "forward", "eat", "stop",
  "groom", ...) from rates, spike counts, time and the eating state only; two readouts may
  not emit the same signal.
- **Behaviour chooser** (`foraging.BehaviourChooser`, hand-made): eat > groom > walk.
  Eating starts and ends by an eating rule (`ReachEating`: head within reach, or a foot on
  food as a stand-in; `BrainEating`: last step's "eat" signal from the proboscis motor
  neurons, `eating_rule = "brain"`). Walking: "stop" halts it, "forward" sets the drive (else
  the fixed `base_drive`), an optional `leg_sugar_brake` (stand-in for leg sweet neurons in the
  nerve cord) scales it while a foot is on sugar, "turn" becomes left/right leg drives
  (`turn_to_drive`), held for the next interval.
- **Movable proboscis** (`proboscis.py`, `proboscis = true`, needs `eating_rule = "brain"`):
  `FlyGymBody(proboscis=True)` adds rostrum and haustellum hinge joints (ranges from the
  flybody model); the `ProboscisReadout` part turns the 24 proboscis motor neurons' spikes
  into an extension signal and the loop passes it to `body.set_proboscis`; the taste sense
  then uses the real labellum tip (`body.labellum_tip_mm()`) and its height above the ground.
- **Provenance**: every part declares brain / measured / hand-made / stand-in; each run
  writes the list to `parts.json` and its manifest, so the hand-made share is visible.
- `scripts/loop_parity.py` checks that a change to the loop leaves runs identical
  (`--resume` also checks that a run continued from a save point equals one run straight).
- `slots.py`: at most four whole-brain processes on this PC at once, shared by every
  script and git worktree (file locks in `~/.cache/fly-reembodiment/brain-slots`).

## Timing and evidence

The low-level controller/physics loop runs at the model timestep. At each coupling
boundary, sample the body and stimulus protocol, encode input, advance the SAME
brain by the coupling duration, decode the interval's neural readout, then hold
that command during the next body interval. This explicit one-interval sample/
hold convention is included in latency estimates. Wall time is independent of
simulation time; an offline run is not automatically real-time.

Record the complete configuration, seed, package versions, source data hashes,
experiment mode, sensory trace, selected rates, decoded commands, position,
orientation and wall timings. Input replay permits paired controls; online
body-derived sensing is a separate mode whose sensory histories can diverge.
Baseline trials never produce biological results. Synthetic fixtures exist only
inside tests. Missing dependencies, data, IDs or nonfinite values fail explicitly.

## Scientific comparisons

A: real connectivity; B: handwritten baseline; C: shuffled real connectivity
with stated preserved statistics; D: targeted silencing. Use identical seeds,
input schedules and decoders for A/C/D. B necessarily has a different selector.
Save both positive and null results. Shuffling is a control, not biological data.
Induced circuits preserve true source nodes/edges but omit boundary input and
cannot establish whole-brain behavior. Population identity/role claims must cite
version-matched annotations and primary literature.

## Work sequence and acceptance

1. M1: test real physics adapter for finite motion and correct timing, run walking
   and opposite turning commands, inspect video and position/yaw traces.
2. M2: verify loaded IDs and data hashes; compare split/continuous runs, measure
   selected downstream spiking; test interventions and invalid inputs.
3. M3: execute real sensory-neural-body loop with a documented mapping; show its
   command changes vanish or differ under causal interventions. An arbitrary
   neural-to-action mapping is engineering feasibility, not recovered behavior.
4. M4: paired pilot control trials and reproducible outputs; do not generalize
   small pilot samples to a statistically established autonomous fly.
5. M5: simulated communications safety tests and a preliminary hardware proposal.
   Manufacturing, firmware, load tests and physical acceptance remain future work.

## Alternatives considered

Eon's batch PyTorch/CUDA runner is a useful acceleration target, but stateful
step parity must be proven before using its output in a closed loop. Building a
new neural engine or an approximate kinematic fly would shorten setup while
weakening scientific provenance, so established Brian2 and MuJoCo engines are
used. BANC is a future path to VNC motor circuitry, subject to annotation and
neuron correspondence validation, not a drop-in substitute for FlyWire IDs.

## Review focus

Never reset brain per frame; never parse large IDs through float; never claim
baseline sensory events passed through neurons; preserve random input fairness;
reject unknown IDs; avoid overstating donor/circuit identity; report actual CPU
performance and distinguish model stability from hardware safety.
