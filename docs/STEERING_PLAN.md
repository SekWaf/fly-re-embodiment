# Plan: make the fly turn toward food the way real flies do (2026-11-28, revised after an independent critique)

Status: PROPOSED, waiting for the owner. Nothing here is decided.

## What real flies do (looked up; details beyond abstracts UNVERIFIED)
- Away from the source, walking flies smell, then **walk faster and turn into the wind**; when the
  smell is lost they **slow down, turn more and search** where they last smelled it. Turning
  integrates odor over several hundred ms (upwind) to seconds (Álvarez-Salvado et al. 2018 eLife
  7:e37815). Wind orientation needs the antennae's wind sense; search needs only smell.
- In turbulent plumes they make random ~30° turns and stop or walk depending on how often odor
  packets arrive (Demir et al. 2020 eLife 9:e57524).
- The two antennae also matter: each receptor spike releases ~40% more transmitter on its own side
  (Gaudry et al. 2013 Nature 493:424), and walking flies read the direction odor moves from the
  timing between the antennae (Kadakia et al. 2022 Nature).
- Wind path: Johnston's organ -> wedge neurons -> WPN, a linear code of wind angle (Suver et al.
  2019 Neuron) -> lateral accessory lobe and compass (Okubo et al. 2020; Currier et al. 2020).
- Odor and wind meet in the fan-shaped body (FB5AB, PFNa -> hΔC; Matheson et al. 2022), but
  silencing FB5AB did not reduce upwind orientation there, and a 2024 addendum says the genetic
  line may label hΔK: this junction is not needed for the first upwind turn.
- Other routes to steering: mushroom-body output -> upwind neurons (Aso et al. 2023 eLife);
  lateral-horn outputs (Dolan et al. 2019 eLife).
- Steering descending neurons: DNa02 left-minus-right predicts turning (high gain), DNa01 (low
  gain), with a measured filter (Rayshubskiy et al., eLife 102230; slope numbers UNVERIFIED);
  walking speed is a separate, symmetric command (Yang et al. 2024 Cell).
- Stopping on encounters partly lives in the nerve cord (Sapkal et al. 2024), absent from our data.

## Why our fly fails (from this project's runs)
1. Wrong strategy: it steers only by left-minus-right smell; it has no upwind-in-odor and no
   search-after-loss.
2. A wind route exists (Johnston's organ -> PS059/PS013 -> DNa02, leaning 5-6 Hz upwind;
   docs/FOOD_SEEKING.md steps 5, 7, 10, 17), but it is buried in steering noise (about ±71 Hz per
   20 ms) and a 6-10 Hz left lean.
3. Every model neuron is silent at rest and recurrent areas either stay silent or switch fully on
   (antennal lobe, FB5AB, optic lobe, compass): weak paths cannot carry a graded signal.
4. The last step (descending neurons -> legs) uses a hand-set scale.

## Phases (each with a pass rule written before running, judged once; measured numbers or labelled stand-ins)
**A. Four cheap checks (hours; decide whether the rest is possible).**
  A1. Below-threshold probe: 8 wind directions x odor on/off; record the summed input (mV, not
      spikes) of wedge cells, PFNa, hΔC/hΔK, PFL3, DNa02. Tuned input = a resting regime could
      help; untuned = no setting will.
  A2. Wiring table, no simulation: synapses per hop against the ~25 needed to fire, for every
      route (wind -> lateral accessory lobe -> DNs; lateral horn / mushroom body -> upwind neurons
      -> DNs; fan-shaped body).
  A3. Target: how many Hz of DNa02 difference per unit of wind angle the fly needs to pass the
      scorecard at today's noise and lean.
  A4. DNa02 wind tuning at 8 angles, compared with the measured linear wind code.
  -> Owner decision: resting activity, with A1's evidence.
**B. Yardstick in the real geometry.** The wind tunnel of Álvarez-Salvado et al. at its size and
  trial length (their time constants are 0.7 s ON, 4.8 s OFF, 9.8 s adaptation; our 12 mm arena
  is too small), with the body, run count from a power calculation. Scorecard: upwind heading and
  speed in odor; slowing and turning after loss; search near last contact. Flies: published model
  (stand-in for a real fly), brain fly, random walker.
**C. Brain to legs.** Turning from DNa02/DNa01 by the measured slope and filter, speed separate;
  the scale is not tuned. Pass on things not used to set it: odorless turn statistics, the
  swapped-antennae test.
**D. Wind like reality.** Wedge neurons reproduce the measured tuning shape; DNa02 turns the right
  way at every wind angle; the effect disappears when the route is cut; new seeds.
**E. Smell ON/OFF like reality.** Measured receptor adaptation (Nagel & Wilson 2011; UNVERIFIED
  until read) and relay depression (Kazama & Wilson 2008); FB5AB graded over >= 3 levels.
  An OFF ("smell just went away") signal probably cannot come from this wiring: if no neuron rises
  after offset, record it as absent.
**F. Smell-meets-wind junction (only if A1 shows tuned input).**
**G. Whole fly.** Primary measure: the scorecard, not food eaten. Arms: brain fly, shuffled
  wiring, wind sense off, antennae swapped. Then the food test.

## Rules
- A failed phase: find where the signal stops before changing anything; no retuning on the same
  seeds; two failed fixes in a row -> stop and report.
- Every hand-made or stand-in part is listed in the run's parts list.

## Owner decisions
1. Resting activity (A keep silent / B real rates where needed / C everywhere): after check A1.
2. If the brain cannot produce search-after-loss (likely): use the published model's ON/OFF
   filters as labelled stand-ins around the brain (hybrid), or leave the fly without search.
