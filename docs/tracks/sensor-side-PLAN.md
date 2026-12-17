# Which side's idle humidity/heat sensors make the strong-smell left lean? (PLAN, 2026-12-06 18:30 PT)

Follows docs/tracks/lean-symmetry-PLAN.md (outside audit). Owner: "Yes, run it" (2026-12-06 18:21).
Diagnostic only: no default, cell or data file changes.

## Question
At smell level 0.17, silencing every unstimulated sense-organ cell removed the equal-smell left lean on
held-out seeds (+4.75 -> -1.00, n=16). 45 of the 48 such cells that fire are humidity/heat receptor
cells (HRN_VP5, HRN_VP1d, TRN_VP1m, TRN_VP2), firing more on the right. Does silencing those four types
on the RIGHT remove the lean, and silencing them on the LEFT (mirror arm) not?

## Arms (one factor at a time; same brain, manifest runs/hungry-pilot/active-24001, level 0.17, 2 s trials)
Each run: arms none / both / left / right, seeds 89-104 (n=16, never used before), --save-all.
- R0 baseline: unchanged.
- R1 silence_right:HRN_VP5+HRN_VP1d+TRN_VP1m+TRN_VP2
- R2 silence_left: same four types (mirror arm)
- R3 silence: same four types, both sides
- R4 silent_sensory (all unstimulated sense-organ cells; reference, reproduces the audit's result on new seeds)

## Input check (rule 4)
From all_counts.npz: in R1/R2/R3 the silenced types fire 0 spikes on the silenced side(s) and their
other side is within 10% of R0; smell receptor spikes per side in every arm within 2% of R0.

## Measure
lean = (DNa02 left - right in "both") - (same in "none"), per seed; mean +/- SE, Welch SE vs R0.
Also DNa02 total in "both", left-only and right-only responses.

## Pass rule (fixed now)
"Right-side sensors" is supported if all hold:
(a) R1 lean under one third of R0 and within 2 SE of zero; (b) R1 DNa02 total in "both" at least 50%
of R0; (c) R2 lean not lower than R0 by 2 Welch SE.
## Counts against
R2 lowers the lean as much as R1 (difference R1 vs R2 within 2 SE), or R1 does not lower it by 2 Welch
SE. If R3 does not match R4 (difference > 2 SE), other unstimulated cells (the remaining 3 firing, or
cells that only fire through them) matter too.

## Cannot show
Whether real flies' humidity/heat cells fire at rest (UNVERIFIED); walking behaviour; the weak-smell
lean (0.044), which the audit found does not depend on these cells; whether any fix is right (owner's call).

## Result (2026-12-06 20:05 PT; seeds 89-104, n=16 per run, all replicate checks identical)
| run | lean +/- SE | fall vs R0 (Welch SE) | DNa02 L/R both | right-only L/R |
|---|---|---|---|---|
| R0 unchanged | +5.38 +/- 0.61 | - | 5.38 / 0.31 | 0.06 / 3.00 |
| R1 right sensors off | +3.19 +/- 0.90 | 2.19 (1.08) | 4.81 / 1.56 | 0.94 / 3.63 |
| R2 left sensors off | +4.44 +/- 0.68 | 0.94 (0.92) | 4.94 / 1.06 | 0.94 / 5.00 |
| R3 both sides off | +0.38 +/- 1.06 | 5.00 (1.23) | 3.31 / 2.94 | 2.63 / 6.50 |
| R4 all idle sense cells off | +0.56 +/- 0.93 | 4.81 (1.11) | 3.75 / 3.19 | 2.44 / 6.88 |

Input check: silenced side(s) 0 spikes; other side within 1% of R0 (checked by hand; the scorer prints
but does not test it); smell receptors within 2% of R0. Rules: (a) false, (b) true, (c) true -> the
pre-set rule FAILS. Counts against: R2 - R1 = 1.25 +/- 1.13 (within 2 SE), so "the right-side sensors
alone cause the lean" is not supported. R1's fall (2.19 +/- 1.08) sits right at the 2 SE limit; R2's is
within noise. R3 - R4 = -0.19 +/- 1.41.
Reading (reviewed): silencing the four types on both sides together brings the lean to +0.38 +/- 1.06,
consistent with zero (an effect up to about 2 not excluded) and indistinguishable from silencing all idle
sense cells. Neither side alone removes it clearly; the data cannot separate "needs both sides" from
"each side adds part of it" (the one-sided falls, 2.19 + 0.94, are smaller than the both-sides fall 5.0:
non-additivity or noise, not tested). Descriptive, not pre-planned: with both sides off, turn-cell
responses to one-sided smell become less side-specific (more spikes on the opposite side), though the
same-side response also rises.
Cannot show: whether real humidity/heat cells fire at rest (UNVERIFIED); walking; the weak-smell lean;
whether it is these cells' own firing or something that runs only through them; a mirrored smell
stimulus (the mirror here is on the silencing); which cell types might carry an effect of up to ~2.8
hidden in R3 vs R4.
Independent review (rule 9): numbers reproduced, no scorer bugs; wording corrections applied above.

## Amendment 1 (20:20 PT, before running): check of the owner-approved change
Owner, 2026-12-06 20:57 ("Yes, change it"): the antennal-lobe "measured" rule now also removes brain-side
excitation onto humidity (HRN_) and temperature (TRN_) receptor terminals, as it already did for smell
receptors. Check on the same seeds 89-104, level 0.17, arms none/both/left/right (N0), plus level 0.044 (N1,
descriptive only; the weak-level lean was not expected to change).
Pass: (i) HRN_/TRN_ cells fire under 1 Hz on average in "none" (input check); (ii) N0 lean within 2 Welch
SE of R3 and under one third of R0; (iii) smell receptor spikes per side within 2% of R0.
Against: N0 lean differs from R3 by more than 2 SE (the change is not equivalent to silencing).

## Deviation (21:06 PT)
N0/N1 and the full test suite were stopped by hand after a few minutes, unseen, because the owner is
restarting the PC. To resume: `bash runs/sensor-fix/queue.sh` (fresh), then
`PYTHONPATH=src .venv/Scripts/python.exe scripts/sensor_fix_score.py`, full pytest, independent review.

## Amendment 1 result (2026-12-07 00:31 PT; seeds 89-104, n=16, replicate checks identical)
Resumed after the deviation above with `bash runs/sensor-fix/queue.sh` (fresh); full test suite 356 passed.
Scorer scripts/sensor_fix_score.py -> runs/sensor-fix/summary.json; picture docs/results/2026-12-07-sensor-fix.png.
| run | lean +/- SE | HRN_/TRN_ Hz in "none" L/R | DNa02 L/R both | right-only L/R |
|---|---|---|---|---|
| R0 old default | +5.38 +/- 0.61 | 31.4 / 37.2 | 5.38 / 0.31 | 0.06 / 3.00 |
| R3 four types silenced | +0.38 +/- 1.06 | 0 / 0 | 3.31 / 2.94 | 2.63 / 6.50 |
| N0 new default | +0.56 +/- 0.93 | 0 / 0 | 3.75 / 3.19 | 2.44 / 6.88 |
| N1 new default, 0.044 (descriptive) | +3.31 +/- 0.48 | 0 / 0 | 3.63 / 0.31 | 0.13 / 0.50 |
N0 - R3 = +0.19 +/- 1.41; N0 - R0 = -4.81 +/- 1.11. Smell receptors 35692 / 48228 vs R0 35679 / 48208 (0.04%).
Pass: (i) true (all 90 HRN_/TRN_ cells, all 8 types, exactly 0 Hz), (ii) true, (iii) true. Against: not triggered.
Not pre-planned: N0's per-trial counts equal R4's (all idle sense cells silenced) in every cell but one untyped
left abdominal sensory cell (826175, ~25 Hz in N0, silenced in R4), which changes no other cell.
Reading (reviewed): in the model, the change makes the humidity/heat cells silent at rest, and the equal strong-smell
left lean falls from +5.4 to +0.6 +/- 0.9, indistinguishable within noise from hand-silencing (difference 0.2 +/- 1.4;
(ii) is a weak equivalence test, a difference up to ~2.8 would pass; the stronger evidence is the zero firing and the
exact match with R4). The weak-smell lean remains (+3.3 +/- 0.5; earlier, seeds 49-56: +3.1 +/- 0.7), cause open.
Cannot show: whether real humidity/heat cells are silent at rest (UNVERIFIED); that the change is right (only that it
equals hand-silencing); the weak-smell lean's cause; other untyped sensory cells that still get brain-side excitation
(e.g. 826175; the rule is name-prefix based); walking, other levels, mirrored layouts, fresh held-out seeds (89-104
were used by the earlier test); differences under ~2-3 spikes; one wiring map only.
Independent review (rule 9): numbers recomputed by a separate agent, no scorer bugs; wording corrections applied.
