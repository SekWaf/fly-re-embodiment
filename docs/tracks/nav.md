# Track A: navigation centre (central complex), 2026-11-28

Goal: real flies find food mainly by "smell it, walk upwind; lose it, search". Can the FlyWire brain
model do that through the central complex (compass + goal + steering)? Everything below uses the fast
engine, no background activity, no antennal-lobe edits. Pre-registered plans and results are in
`runs/nav-map`, `runs/nav-compass`, `runs/nav-phased`, `runs/nav-odorwind` (main checkout, not in git).

## Short answer
- Compass heading, goal comparison and steering output DO work in the model, once the compass is
  grouped by heading and the goal input is driven in the right phase (below).
- The two ends do NOT: smell does not reach PFL3 (the stage that compares heading and goal), and wind
  direction never reaches the compass. So "smell gates upwind steering" cannot happen inside this
  model. A stand-in for the upwind direction and the smell gate is built; PFL3 -> DNa02 stays real.

## 1. Which EPG neuron is which heading (from wiring only)
The annotation table has no bridge glomerulus or wedge column. `brain/compass.py` clusters the 47 EPG
by what they synapse onto in the bridge (16 groups, 3 neurons each, the similarity matrix has 16 large
eigenvalues then a gap), links groups through EPG -> PEN -> EPG, and puts them on a ring with the
graph Laplacian. Checks:
- PFL3, PFL1 and PEN neurons read neighbouring groups: ring order beats 500 random orders (p = 0.002
  each; PEN true 0.91 vs 0.50 random, PFL3 0.95 vs 0.85, PFL1 0.98 vs 0.90). Weak for PFL because each
  reads only one or two groups.
- Independent check: left and right PFL3 paired by shared fan-shaped-body inputs only (mean cosine 0.93,
  not using the map) read EPG headings 122-181 degrees apart, median 138; the real fly's two PFL3
  populations read heading copies shifted by -67.5 and +67.5 degrees = 135 (Westeinde et al. 2024, read
  on PMC; the goal cell type is not named there).
The ring has no north and no direction; `HeadingSense` carries the calibration.

## 2. Heading x goal -> PFL3 -> DNa02
Pre-set tests failed, but the pattern is there.
- Goal driven whole (no phase, `runs/nav-compass`): PFL3 stays at 0-0.6 Hz (FC2B), 3-5 Hz (FC2 A+B+C),
  58 Hz flat (hDeltaA+I+M, saturated), 0 Hz (hDeltaC). Heading adds 0-1.9 Hz, rule (>= 2 Hz in 7/8
  seeds) not met. By wiring, a phase-free goal cannot make left-minus-right depend on heading.
- Goal given a phase from the wiring (`runs/nav-phased`, 8 seeds, shuffled and PFL3-silenced controls):
  rules R1 (conjunction lift >= 2 Hz) and R3 (sign of DNa02 left-minus-right follows heading minus goal,
  both goals, controls clean) NOT met: the goal alone already fires PFL3, the heading input only tunes
  it by +-1 to 1.5 Hz, and EPG reaches DNa02 by other routes (the silenced control still shows a
  heading-dependent difference).
- Exploratory (after looking): PFL3 right peaks at heading = goal + 67.5 degrees and PFL3 left at goal -
  67.5 (8/8 seeds for FC2, 6-8/8 for hDeltaA+I+M); PFL3's own part of DNa02 left-minus-right, with the
  constant lean removed, correlates with sin(heading - goal) in 8/8 seeds for both goal sets, both goals
  (r 0.49-0.98). Shuffled wiring: PFL3 0.0 Hz.
- Size: DNa02 left-minus-right swings by 10-40 Hz over a full turn of heading in a 1 s window. The
  closed-loop steering noise is 71 Hz per 20 ms step (docs/FOOD_SEEKING.md step 13), so this needs the
  0.3 s smoothing and a lean correction (the PFL3-silenced model leans +10 Hz).

## 3. Smell + wind (`runs/nav-odorwind`, 8 seeds, source brain)
All three pre-set rules fail. Stage rates with smell on (off): vinegar receptors -> FB5AB 72.6 (0) -> hDeltaC
2.5 (0) -> FC2B 0.6 (0) -> hDeltaM 0 -> PFL3 0.01 (0.14). Wind alone changes EPG, PFN, LNO and Delta7 by
< 1 Hz. DNa02 rises with smell (26 vs 9 Hz) but one-sidedly (the model's left lean), not by wind side.
Where and why:
- The signal stops between FB5AB and PFL3, not at the receptors. FB5AB feeds hDeltaC strongly (630
  synapses per FB5AB neuron) but each hDeltaC has many inputs (about 60 synapses from FB5AB), so it fires
  at 2.5 Hz; hDeltaC -> FC2B works only weakly (FC2B 7.7 Hz when 11 hDeltaC fire at 29 Hz); FC2B -> PFL3 is
  33 synapses per PFL3, and driving all 28 FC2B at 100 Hz leaves PFL3 at 0.0-0.6 Hz. PFL3 needs about 100+
  synapses of simultaneous drive in this model (hDeltaA+I+M, about 210 per PFL3, give 19-58 Hz). FC2 also
  excites FB5A (83 Hz), which inhibits PFL3 and hDeltaM.
- Wind: Johnston's organ C/E reaches the compass only 3-4 synapses downstream (fractions of input of about
  0.3% at EPG after four hops, PFNp 0.3% after three), so there is no 0.5 Hz of it at any stage.
- Cause: every model neuron is silent at rest and needs about 7 mV of summed input; real central-complex
  neurons rest near threshold, so small inputs tune them. The smallest measured fix would be a resting
  regime for central-complex neurons from physiology (UNVERIFIED which rates; `runs/bg-regime` showed a
  uniform 2 Hz background gives no persistence). Not applied: the owner declined background activity.

## 4. Parts built for the loop (`src/fly_reembodiment/navigation.py`, tests/test_navigation.py)
- `HeadingSense` (stand-in): EPG bump at the body's yaw. Default sign -1 comes from the ring direction
  and left-turn = positive; UNVERIFIED in the closed loop, needs a flip test.
- `UpwindGoalSense` (stand-in + hand-made gate): goal neurons (from `compass.goal_phases`, for example
  FC2 A+B+C or hDeltaA+I+M, driven at 100 Hz as in the test) at the compass phase of the upwind direction,
  switched on by a gate on the context (give it a brain signal such as the FB5AB rate). Wind direction in the
  compass is not brain.
- `GoalSense` (hand-made): fixed-rate gated drive of any neuron set.
- `CxSteeringReadout` (brain + hand-made decoder): DNa02 left-minus-right, low-pass, tanh, `lean` option.
- Helpers: `brain/compass.py` (`build_compass_map`, `pfl3_columns`, `goal_phases`, `phase_bump`).
Scripts: `scripts/nav_map.py`, `nav_compass_test.py`, `nav_phased_test.py` (+ `nav_phased_explore.py`),
`nav_odor_wind_test.py`.

## 5. Wired into the loop, calibrated, flip-tested and run in the plume (2026-11-28, second round)
Wiring: `config["navigation_cx"] = {...}` (keys in `navigation.CX_KEYS`) makes `make_parts` add HeadingSense,
UpwindGoalSense gated by a `RateGate` readout on FB5AB, and CxSteeringReadout, which replaces
`SteeringReadout` as the only "turn" emitter (`silence_pfl3` = control). Off by default: `scripts/loop_parity.py`
brain_full, brain_sight, brain_wind and handmade are SAME against `runs/loop-parity/after3`.
- Calibration (`runs/nav-cx-cal2`, the loop's brain with bilateral balance, ipsilateral boost and one-sided
  connections removed): FB5AB is all-or-nothing (0 Hz without smell, 73-75 Hz from 10 Hz of receptor drive up), so the
  gate is a smell detector, not a level. Goal set hDeltaA+I+M (PFL3 part of DNa02 left-minus-right std 6.7 Hz over
  headings, FC2 5.8), lean 0.064. A first calibration on a brain WITHOUT the symmetry edits (`runs/nav-cx-cal`) showed
  smell sending DNa02 almost entirely left (lean 0.97); not used. Steps 1-3 above also ran on that unedited brain.
- Flip test (`runs/nav-flip`, 8 runs per arm, 4 s, food behind, gate forced open): pre-set rules not met (sign -1:
  yaw error to upwind fell by >= 20 deg in 6/8, bar 7; sign +1: 2/8, bar <= 1; PFL3 silenced 3/8, met). Mean fall
  74 deg (sign -1), 19 (sign +1), 5 (PFL3 silenced); sign -1 beat sign +1 in 8/8 paired runs. Sign -1 kept.
- Plume test (`runs/nav-plume`, seeds 330-337, run despite the flip rule, labelled deviation): primary rule NOT MET.
  Progress toward the first food: cx beats the current brain steering in 0/8 and the PFL3-silenced arm in 1/8; nobody
  ate the first food in 10 s. The central-complex arm walks steadily (10.9 mm/s, current brain 5.2) and stays within
  50 degrees of upwind on average, but the PFL3-silenced arm does as well or better (35 degrees).
Conclusion: the compass-goal comparison turns the body the right way when forced (flip test) but gives no
advantage in the plume. Likely reasons, not tested: the gate is a switch that is open all the time in the plume, so the
brain adds no information about odor level or loss; the goal is a fixed-phase drive; the PFL3 signal (about 7 Hz of
DNa02 left-minus-right) is small against the steering noise.
