# Fitted rate model v2: downstream targets, same held-out side test PLAN (2026-12-11, D-FLY-12 A)

Follows docs/tracks/rate-fit-PLAN.md (v1: FAIL, direction right in 5/5 fits, size ~100x too small; the odor
signal died after the antennal lobe because nothing downstream was fitted). Written before the 5 v2 fits run.

**Not blind:** v1's held-out result was seen before v2 was designed. v2 was designed to let signals pass the
lateral horn and mushroom body, using only recordings that are not the held-out study. The pass rule below is
v1's, unchanged. Setup choices were made on smoke fits (seeds 89-97) by fit numbers only; their held-out
numbers were never opened, and those files were deleted unread.

## Question
Same as v1: with per-type numbers fitted to recordings that do NOT include the held-out study, does smell on
one antenna raise DNa02 on the same side, and does it flip when mirrored, with real size (pass line +3 Hz)?

## Model changes from v1 (src/fly_reembodiment/brain/ratemodel.py options, off by default)
- `norm_in=True`: each cell's inputs are divided by its total synapse count, so gain 1 means "the synapse-weighted
  mean of its inputs". Reason: in v1 one global strength had to serve cells with a few inputs and cells with
  thousands; raising it to pass smell made busy loops run away, so the fit kept it low and starved the rest.
- `pre_gain=True`: a second per-type number scales each cell type's output (so excitatory and inhibitory
  inputs to one cell can differ in strength; in v1 they cancelled in the lateral horn). Shared left/right.
- Global strength fixed at 1.0 (not fitted). Rollback: if the fit loss jumps above 3x its best, parameters go
  back to the best and the step halves; the final parameters are the best seen (by fit loss only).
- Fitting: Adam lr 0.05, gradient norm clipped at 1, gradient leak through silent cells 0.1 (v1: 0.01).
- Unchanged: wiring (MaleCNS + owner-approved mirrored left smell cells), time constants, 0.4 s per condition.

## Fit targets: v1 targets plus (none from Rayshubskiy 2025 / 2020 preprint)
Odor = DoOR 2.0 merged response x receptor maximum (Hz) added to the matching ORNs on both antennae
(runs/rate-fit/odor_glom_hz.json). Concentration matching to each study is UNVERIFIED.
1. Lateral horn, Frechter et al. 2019 (per type, recomputed from the supplementary files; mean +- SD):
   15 types (AD1c1 has no MaleCNS match). Resting rate and change to (E)-2-hexenal and geranyl acetate.
   Cells: MaleCNS type equal to "LH"+name or starting with it plus "_".
2. Mushroom body outputs, Vrontou et al. 2021: MBON18 1.8 -> 35.1 Hz, MBON11 5.8 -> 63.0, MBON06 7.9 -> 39.0
   (rest -> odor; model odor = mean over 4-methylcyclohexanol, 3-octanol, isopentyl acetate, ethyl acetate).
3. Kenyon cells, Turner et al. 2008: mean resting rate at most 0.5 Hz (measured 0.1 +- 0.4); per odor
   1-11% of Kenyon cells rise by more than 1 Hz (measured 6 +- 5%).
4. DNa02 resting rate 19 Hz, tolerance 10 (Yang et al. 2024, not walking, 4 flies, range 8-38).
   This is a resting rate only; no DNa02 odor or side data is used.

## Replicates
5 fits, seeds 10-14, 400 steps each, starting gains jittered 5%.

## Held-out test and pass rule: identical to v1 (frozen)
Every ORN on one antenna +A Hz; arms LEFT, RIGHT, BOTH, NONE; A = 30 primary, 10 and 60 secondary.
Pass per fit: LEFT dL >= +3 Hz and dL - dR >= 3 Hz; RIGHT dR >= +3 Hz and dR - dL >= 3 Hz.
Overall PASS: at least 4 of 5 fits at A = 30.
Counts against: same-side not larger than other side in either mirrored arm, or both cells moving together.
Reported, not scored: DNa01, BOTH arm, fit quality per target, fraction of cells silent at rest.

## What this cannot show
- Everything v1 could not (timing, walking, uniqueness of the fitted numbers, unknown fictive-odor strength,
  no spikes).
- Not a blind test (see above). A pass shows the fitted brain carries the side signal at real size; it does not
  show the fitted numbers are the real ones.
- DoOR odor strengths are at high concentration; the recorded studies used various dilutions.

## Result (2026-12-11 19:57; NOT yet independently reviewed)
**Verdict under the frozen rule: FAIL** (0 of 5 fits pass at A = 30, 10 or 60). All 5 fits ran 400 steps and
saved results; each script then crashed on its final print line (KeyError), after saving. That line is fixed;
nothing was rerun. Files: runs/rate-fit/results_v2/seed10-14.json, score.json.

| Held-out, A = 30, change in DNa02 vs NONE (Hz), mean +- sd, 5 fits | left cell | right cell |
|---|---:|---:|
| LEFT antenna | +0.08 +- 0.25 | -0.04 +- 0.15 |
| RIGHT antenna | -0.06 +- 0.23 | +0.10 +- 0.21 |

- Per fit (L arm left/right; R arm left/right): seed 10 +0.33/+0.07, +0.04/+0.27; seed 11 -0.32/-0.31,
  -0.46/-0.26 (both cells fall: counts against); seed 12 +0.22/+0.04, +0.07/+0.15; seed 13 +0.03/-0.01,
  -0.03/+0.17; seed 14 +0.12/+0.02, +0.07/+0.19. Same side larger in both arms in 4 of 5 fits; all changes
  under 0.5 Hz against the 3 Hz pass line. Less consistent than v1.
- Downstream fit (partly met): DNa02 rests at 18-21 Hz (target 19); MBON odor responses MBON18 28-41
  (target 35), MBON11 39-63 (63), MBON06 23-44 (39); lateral-horn odor responses mean absolute error 7.8-9.0
  Hz over 30 targets, with misses such as AD1a4 to geranyl acetate 0.7-7.9 Hz against 30.5. Kenyon cells
  responding (>1 Hz) 2.0-13.5% per odor; 21 of 30 fit-odor pairs above the planned 11% ceiling.
  Cells below 0.5 Hz at rest: 38-47%.
- The antennal-lobe fit got worse than v1: Olsen PN responses at x = 30, per fit, 2.6-21.7 Hz against
  targets 51-134 (v1: 30-142); Gaudry DM1 ratio 1.29-1.49 per fit (target 1.86). Every fit halved its step
  five times. Which v2 change (input normalisation, output strengths, new targets, optimizer settings) caused
  this is not resolved: they changed together.
- Not located: where the response weakens. The v1-v2 cells feeding DNa02 did change from their starting
  values (review V: 1,109-1,112 of 1,112 inputs), and one input, SIP022, rose 0.8-1.2 Hz to LEFT +30, yet
  DNa02 moved under 0.5 Hz. An earlier draft said the in-between cells were unconstrained; that was wrong.

## Independent review (Astra, review V, 2026-12-11 20:05) and fixes
FAIL stands (0/5 at 10, 30, 60 Hz; reproduced from checkpoints; no held-out number in any fit loss; Yang 2024
resting target independent). Corrections applied above (no cause claimed; downstream fit partly met; per-fit
ranges). Same notes as v1 on the Olsen 53-type target, the Gaudry loss form, palp ORNs in the held-out
stimulus and rounding. norm_in divides by the absolute row sum of the signed wiring, which leaves out
connections of unknown transmitter sign.
