# Walking mode: wind gain x direction, and a count-matched arm, held still (PLAN)

Registered 2026-12-08 01:30 PT, before any scored trial (a 0.2 s smoke on seed 137 is engineering).
Owner away; D-FLY-5 NOT answered: walking mode stays off in the model default; exploratory evidence only. Wind gains
5/15/40 are the owner-approved sweep values (D-FLY-4 option D). Advisor input: Fable 5.2 high via the owner's API
(runs/orchestra/fable-answer-2.md, 2026-12-08 01:05).
Runner: scripts/walkmode_gain_run.py. Scorer: scripts/walkmode_gain_score.py (written before scoring).

## Why
Previous test (docs/tracks/walkmode-wind-PLAN.md, FAIL): with walking mode on, wind BRAKES both turn cells.
DNa02 L/R spikes per 4 s, smell 0: wind off 72/78, left wind 61/51, right wind 15/22 (right wind removes ~80%).
Saved-count trace (observation, scripts/walkmode_input_trace.py, walkmode_upstream.py): right wind drives
GNG316 -> DNpe023 -> MDN (backward-walking command cells, ~40 Hz each vs ~6 Hz in left wind), which recruit
inhibitory GNG562, LAL046, PS059, GNG515, LAL120_a, CB0677 onto both DNa02. Antennal touch drives MDN backing-up in
real flies (bioRxiv 2025.07.22.666129; not re-checked in detail), so the pathway may be real; the strength and
one-sidedness are the question. The male map has more JO cells on the left antenna (C 46/22, E 157/110).

## Questions
Q1 (gain): how do the brake and the wind side difference change with wind gain 5/15/40?
Q2 (count-matched): is the left/right brake asymmetry due to the left antenna's larger JO cell count, or to the
wiring downstream?

## Fixed settings (same as walkmode-wind-PLAN unless stated)
Male map current defaults (runs/hungry-pilot/active-24001/manifest.json config), 24 h hunger, measured ORN 8 Hz
resting, measured DNa01+DNa02 decoder (gain 4 deg/s per Hz; see note below), wind encoder axis 45 deg, walking mode ON
at 177 Hz x 2 mV on both DNa02, smell 0.044 on both antennae, 4 s, 20 ms steps, no pre-history.
Seeds 137-144 (new development seeds; held-out 24100-24111 untouched). n = 8 per arm, 96 trials; one repeat per
worker must be identical.

## Arms per seed (12)
- wind off
- gain 5, 15, 40 Hz per JO cell x wind from left / right / front (9)
- count-matched, gain 15, wind from left / right (2): left-antenna JO rates scaled C_left x 22/46, E_left x 110/157,
  so the two antennae's summed inputs are mirror-equal (left wind: C_left 233 + E_right 1167 Hz; right wind:
  C_right 233 + E_left 1167 Hz). Diagnostic only; evening out counts as a model setting is the owner's call.
Factor in Q1: gain (all else equal). Factor in Q2: matched vs standard at gain 15. Mirrored control: left vs right.

## Measures
- Per trial: yaw (mean decoded turn, deg/s, + = left); DNa02 left, right spikes; MDN, DNpe023, GNG316 spikes (from
  all-cell counts).
- Brake B(arm) = 1 - (DNa02 L+R)(arm) / (DNa02 L+R)(wind off), same seed.
- Side difference H(gain) = (yaw[left] - yaw[right]) / 2, same seed.
- Brake asymmetry A = B(right) - B(left), same seed; A_std at gain 15 standard, A_match for matched arms.
- Shift from wind off per arm: yaw(arm) - yaw(off) (reported, advisor point on mirror control).
- Input check first (rule 4): JO active groups' spikes per cell exceed wind-off (mean > SD over seeds) in every wind
  arm; matched arms: left-antenna JO spikes per cell lower than in the standard arm. Wind-off DNa02 L and R each
  15-25 Hz and |L-R| < 5 Hz (means over seeds). If these fail, the result is "not readable".

## Predictions and pass rules (each mean reported with SD, n = 8)
Pairing by seed is nominal: arms diverge from the first step (the drive and wind draw random numbers), so "paired SD"
is simply the SD of the 8 per-seed differences. "Beyond SD" = |mean| > SD of those 8 values. Every directional
comparison below also needs the same sign in at least 6 of 8 seeds.
Q1 (advisor's registered prediction): (a) B grows with gain: for left and right wind separately, B(15) - B(5) and
B(40) - B(15) each > 0 beyond SD, >= 6/8 seeds. A step that falls beyond SD (>= 6/8 seeds negative) counts against
(a). (b) H peaks at 15 or below: H40 - H15 < 0 beyond SD, >= 6/8 seeds. If mean B(right, 40) >= 0.95 the H
comparison at 40 is "floor-limited" (H can fall only because yaw goes to zero), neither pass nor counts-against.
H40 - H15 > 0 beyond SD (>= 6/8) counts against (b). Verdict: "prediction holds" if (a) and (b) hold; "counts
against" if either counts against; "floor-limited" as above; otherwise "mixed".
Q2: if A_std is not > 0 beyond SD (>= 6/8 seeds): "no asymmetry to explain". Else "cell count explains the
asymmetry" if (A_std - A_match) > 0 beyond SD and >= 6/8 seeds AND |A_match| <= its SD; "wiring" if A_match > 0
beyond SD (>= 6/8) and (A_std - A_match) within its SD; otherwise "partial".
Front-wind arms are descriptive only (brake and shift from wind off); no rule uses them.
The gain-15 standard arms serve both Q1 and Q2.
No pass bar for steering here: this is a mechanism test; steering is judged only by a registered steering test.

## Cannot show
Anything closed-loop, walking or eating; behaviour at other walking-mode rates or the real cause of walking-state
firing; whether real flies' DNa02 drop in wind (unknown); whether MDN recruitment by wind is real in strength; front
vs rear asymmetry (rear omitted); smell gating (single smell level). Matched arms scale firing rates only, not per-cell
connectivity or which cells; they cannot say which wiring step causes a remaining asymmetry.

## Note on the decoder gain (advisor point)
motor.py records Fig. 3C two-cell slope ~7 deg/s per Hz of L-R vs the applied 4. Checked tonight on the one dual
DNa02 recording under 100 MB (Dataverse 11634640, scripts/dna02_dual_gain.py, runs/dna02-dual/gain.json): 65 s of
walking, slope of yaw on rate difference 3.4-5.2 deg/s per Hz (1 s / 0.1 s bins, lags 0-0.2 s; r ~0.3). Supports 4,
does not settle it (one fly, weak correlation). Gain unchanged.

## Plan review (2026-12-08 01:40 PT, independent agent, before any scored trial)
Verdict OK after fixes; runner checked correct (12 arms, seeds, matched scaling, replicate index, no state leakage).
Applied before scoring: nominal pairing and "beyond SD" defined; >= 6/8 same-sign rule; Q1 floor-limited clause and
counts-against for the brake steps; Q2 "no asymmetry to explain"; wind-off |L-R| < 5 Hz check; front arms
descriptive; "cannot show" says matching scales rates, not connectivity; scorer committed with this plan.

## Result (2026-12-08 02:15 PT; independent review 02:20: result stands, re-score byte-identical, wording corrected)
runs/walkmode-gain/score.json; picture docs/results/2026-12-08-wind-gain-matched.png. All 26 input checks pass;
repeats identical. No deviations.
- Q1: "floor-limited (brake grows)". Brake (share of DNa02 firing removed vs wind off) grows at every step in 8/8
  seeds: left wind 0.05 / 0.25 / 0.77, right 0.00 / 0.75 / 0.99, front 0.17 / 0.67 / 0.99 at gain 5 / 15 / 40.
  Brake(right, 40) = 0.99 >= 0.95, so the H fall at 40 (H 6.8 / 7.0 / 0.0, SD 6.8 / 5.0 / 3.0) is floor-limited.
- Q2: "cell count explains the asymmetry". Rate-matching the left antenna's wind cells (C_left x 22/46, E_left x
  110/157, in both wind arms) removes most of the one-sided brake: right-wind brake 75% -> 20%, left 25% -> 14%; MDN
  per cell 40 -> 7 Hz in right wind. Brake asymmetry 0.49 (SD 0.24, 8/8) -> 0.07 (SD 0.28), difference 0.43 (SD 0.24,
  8/8). The left antenna's larger cell count (rates only) accounts for the asymmetry in this model; per-cell wiring is
  also stronger on the left (lateral-signal-trace.md) but this test did not isolate it.
- Descriptive (not a registered rule; pairing nominal): H rises 7.0 -> 14.2 deg/s (matched SD 7.0, 8/8 positive).
  Matched arms: left wind +7, right wind -21 deg/s; wind off +9.8 (a left lean). Every wind arm, front included
  (-14, 0/8 positive), lowers the left lean; only the left-vs-right difference is informative, not absolute direction.
- Cannot show (review): turning in a walking fly (held still, no closed loop); a steering pass (14.2 < 20 bar);
  per-cell wiring effects (matching scales rates only); whether wind recruits MDN this strongly in real flies; other
  gains, smell levels, rear wind.
