# Pre-registration: does turning input from ascending neurons move the compass heading signal? (2026-11-28)

Written BEFORE any run of scripts/ascending_test.py (same run as runs/ascending-walk; same brains and seeds 900-907).

## Question
Real flies: the EPG bump rotates when the fly turns, also in the dark. In the model a stand-in (HeadingSense) drives the
EPG bump from the body's yaw. Here the bump is held at a heading phi0 by that stand-in (100 Hz, cosine, half width 90 deg,
as in the loop), and the turn AN group (24 WED-named ANs, hand-set 100 Hz on the ipsilateral side and 0 on the other;
walk group 100 Hz on) tells the brain "turning left" or "turning right". Does the compass move the right way?

## Trials per seed (seeds 900-907), 1.5 s each, two held headings phi0 = cmap.phase_rad[0] and [8] (opposite sides of the ring)
bump only | bump + left turn ANs | bump + right turn ANs  (walk group on in the turn trials and in bump only).
Readout (the "compass heading signal"): circular mean phase of the EPG population vector built only from EPG neurons the
stand-in does NOT drive (rate weights, ring phases from brain.compass); needs a mean undriven-EPG rate of at least 1 Hz
per neuron, else "no signal". Also recorded, not judged: PEN left-minus-right rate (the real turn mechanism).
Expected direction: HeadingSense uses sign -1 (phase = -yaw): a left turn (yaw up) must move the phase DOWN, a right turn UP.
d = wrap(phase(right turn) - phase(left turn)); expected d > 0.

## Pass rules (`loop` brain)
- B1: for each of the two headings, "signal" present in at least 7 of 8 seeds, d > 0 in at least 7 of 8 seeds, and median
  d >= 10 degrees.
- B2: shuffled control: median |d| over seeds below half the `loop` median (or no signal), and B1 holds.
- Verdict B = MET only if B1 and B2 hold. If NOT MET, trace: AN -> (PEN, EPG) stage rates and input fractions
  (scripts/ascending_test.py trace); report which stage the turn signal stops at.

## Caveats stated in advance
Which AN side label (left/right in the annotation) is body-left is UNVERIFIED. Real compass rotation needs a PEN asymmetry the
model's silent-at-rest neurons may not give; a failure here is a model fact, not a code error, if the trace shows the signal stops
before EPG/PEN.

## Result (same run as runs/ascending-walk)
Verdict B: NOT MET (B1 fails: no undriven-EPG signal in any seed; B2 therefore not met).
- Undriven EPG neurons stayed below 1 Hz mean in every trial of both headings (0 of 8 seeds with a signal, both headings, all brains), so no phase and no d.
  The driven EPG (the stand-in bump) is forced by Poisson input and cannot move.
- Recorded, not judged (`loop` brain, mean over 8 seeds, mean over all PEN neurons per side, Hz; left-minus-right):
  heading 0: no turn input 5.7, left-turn ANs 1.2, right-turn ANs 8.7. Heading 8: 3.6, -1.5, 6.8. (PEN_a stay at 0; PEN_b carry it: heading 0 left/right PEN_b 52.9/42.1 with no turn
  input, 46.1/43.8 with left-turn ANs, 56.4/39.8 with right-turn ANs.) So the turn input does reach PEN_b and changes the left-right difference in a side-dependent way
  (right-turn minus left-turn: +7.6 and +8.4 Hz). The `shuffled` brain has PEN at 0 in every trial (shuffling also removes the bump-to-PEN path), so it cannot say whether this
  is the wiring; a symmetric-drive or turn-group-silenced control was not in the plan. Which sign real PEN rotation needs, and whether AN side labels equal body side, are UNVERIFIED.
- Why the compass heading signal does not move: the held bump clamps the driven EPG, and the PEN asymmetry would have to lift undriven EPG neurons above rest; they stay below 1 Hz
  (the model's neurons are silent at rest and hold no memory, docs/tracks/nav.md). Trace: the 24 turn ANs feed DNa01/02 directly (up to 0.8% of their input) and about 1,900 other
  neurons in one step; no EPG, PEN or PFL3 neuron is a direct target; the PEN effect arrives 2 or more synapses downstream.
- Whether a turn signal can rotate a bump the model holds itself cannot be tested here (the model cannot hold one); that needs a persistent compass first.
