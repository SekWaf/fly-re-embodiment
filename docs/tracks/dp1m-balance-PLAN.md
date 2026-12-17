# Does the weaker right DP1m receptor firing cause the left lean? (MaleCNS, mirrored CB0683), plan

Written 2026-12-06 07:40 PT before any run (AGENTS.md "Unbiased tests").

## Background (observations, `mirror-match-PLAN.md` Result and follow-ups)
With the mirrored right CB0683, the first left/right mismatch on the smell-to-turn path is
CB0683 itself (70.5 vs 34.2 spikes to one-sided smell, identical mirrored wiring). Its main
input is 431 synapses from DP1m smell receptors. Right DP1m receptors fire much less than left
ones to the same smell (evoked 18.8 vs 31.7 spikes per cell; at rest 1.2 vs 4.3), while DM1, VA2
and DM4 receptors match. The male map has 17 left / 14 right DP1m receptor cells (female map
FlyWire 16 / 16), and each right cell receives about 28% more synapses from inhibitory local
cells (e.g. lLN2F_b 206 vs 161 per cell).

## Question
If DP1m receptor firing is made equal on the two sides (diagnostic only: scaling the smell input
rate to one side's DP1m receptor cells), do the right CB0683 and right turn cell answer
right-side smell as strongly as the left ones answer left-side smell, and does equal smell stop
leaning left?

## Arms (one factor: DP1m receptor input on one side)
All: mirrored model (defaults), still fly, level 0.17, 2 s, arms none/left/right/both.
- A, unchanged: the `runs/mirror-match` recording (seeds 1-16; the run is deterministic and its
  replicate check passed, so it is reused rather than re-run).
- B, right raised: right DP1m input rate x k_up.
- C, left lowered (mirrored arm): left DP1m input rate x k_down.
k_up and k_down are chosen on calibration seeds 101-104 (never the test seeds): the factor
whose evoked DP1m firing per cell (one-sided smell, own side) comes closest to the other side's
unchanged value. Test seeds 1-16.

## Input check (rule 4)
Report DP1m receptor firing per side per arm; B and C count only if the scaled side's evoked
DP1m firing per cell is within 15% of the other side's.

## Measure and pass rules, fixed now
Lean = (left DNa02 - right DNa02) in "both" minus the same in "none", per seed.
1. Lean removed: in B and in C, |lean| < 2 SE (Welch, per-seed) or < one third of A's lean.
2. Mirror: in B and in C, right-only right DNa02 response (minus none) / left-only left DNa02
   response is 0.7-1.4, and the CB0683 right/left one-sided ratio is 0.7-1.4.
Counts for the idea (DP1m imbalance is the main cause of the remaining lean): 1 and 2 pass in
both B and C. Against: lean stays above two thirds of A's in both B and C.
Partial: anything else, reported as is.

## What it cannot show
Scaling input rate is a diagnostic, not a model fix: it does not say whether the male right
DP1m glomerulus is under-traced, or whether real flies differ by side. It cannot rule out other
smaller asymmetries (CB3065, CRE011 and local cells also differ). Held-still fly, constant smell;
nothing about walking toward food.

## Amendment 1 (07:55 PT, after independent review, before any test run; calibration running)
- Seeds: the DP1m idea came from seeds 1-16, so the test uses fresh seeds 17-32 for every arm;
  arm A is re-run on them (not reused).
- Choosing k: grid right x{1.7, 2.5}, left x{0.6} on seeds 101-104 (running), then linear
  interpolation in log k between the two right points; one confirming calibration run at the
  chosen k if it lies outside the grid. Accept k if the scaled side's evoked DP1m firing per cell
  is within 15% of the other side's; if not reachable, report B or C as failed input check, no
  verdict for that arm. Scaling multiplies the whole input rate, so rest firing will not match
  (left 4.3 vs right 1.2 per cell); both reported.
- Specificity control, arm D: right DM1 receptor input x k_up (same factor as B). If D also removes
  the lean, the effect is not specific to DP1m.
- Replicate check of the scaled code path: seed 17, all arms, `--scale-input DP1m:right:1.0` must
  give counts identical to arm A.
- Rule 1 tightened: |lean| < 2 SE (Welch) AND < one third of A's lean.
- Rule 2 estimator: ratio of seed means; 95% bootstrap interval over seeds (10,000 resamples)
  must lie inside 0.6-1.6 and the point estimate inside 0.7-1.4.
- Input check also reports every other receptor type per side (must be within 2% of A) and
  CB0683's firing.

## Calibration (08:00 PT, seeds 101-104, `scripts/dp1m_calib.py`)
DP1m evoked per cell, own side: unchanged L 31.1 / R 19.5; right x1.7 -> R 55.4; right x2.5 ->
R 101.9; left x0.6 -> L 12.6. Strongly nonlinear, so the target lies between k=1 and the grid.
Deviation: interpolation (log k) uses the unchanged k=1 point and the nearest grid point:
right k_up = 1.19, left k_down = 0.73; both confirmed on seeds 101-104 before use.
Confirmed: right x1.19 -> R 27.4 vs L 30.9 (12% short, within 15%); left x0.73 -> L 17.8 vs R 19.3
(8% short). Accepted. Already visible on the calibration seeds: with DP1m matched, CB0683 stays
unequal (right x1.19: L 70.0 / R 45.8; left x0.73: L 49.0 / R 34.2), so DP1m is at most part of it.
Test arms on seeds 17-32: A unchanged, B DP1m:right:1.19, C DP1m:left:0.73, D DM1:right:1.19,
R replicate (seed 17, DP1m:right:1.0).

## Result (08:30 PT, seeds 17-32, `scripts/dp1m_balance_score.py`, runs/dp1m-test/summary.json)
Replicate checks: every run reproduced its first trial exactly; the scaled code path at x1.0
gave counts identical to arm A. Input checks pass: DP1m evoked per cell B right 27.6 vs left 30.2
(9% short), C left 17.9 vs right 19.7 (9% short); all other receptors identical to A (DM1/VA2
receptor ratios 1.000); in D right DM1/VA2 receptor firing rose about 10%.

| arm | lean (both - none), mean +/- SE | DNa02 right/left one-sided (95% CI) | CB0683 right/left (95% CI) | CB0683 L / R spikes |
|---|---|---|---|---|
| A unchanged | 4.38 +/- 0.60 | 0.62 (0.46-0.83) | 0.51 (0.48-0.55) | 67.9 / 34.8 |
| B right DP1m x1.19 | 5.06 +/- 0.84 | 0.84 (0.61-1.12) | 0.65 (0.62-0.68) | 68.8 / 44.7 |
| C left DP1m x0.73 | 4.13 +/- 0.66 | 1.13 (0.77-1.84) | 0.75 (0.68-0.82) | 47.9 / 35.7 |
| D right DM1 x1.19 (control) | 4.19 +/- 0.51 | 0.40 (0.25-0.60) | 0.58 (0.55-0.61) | 69.7 / 40.5 |

Rule 1 (lean removed) FAILS in B and C; the "against" condition holds (lean above two thirds of
A in both). Rule 2 FAILS (CB0683 ratio stays below 0.7 in B and only reaches 0.75 in C). Verdict
by the pre-set rules: AGAINST. Matching DP1m receptor firing does not remove the left lean under
equal smell; a minor share cannot be excluded (paired change from A: B +0.69 +/- 0.97, C -0.25
+/- 0.82, so a reduction of up to about a third is not resolved). It narrows the one-sided gap of
CB0683 (0.51 -> 0.65-0.75); for the turn cell the intervals overlap A's, so no change is shown.
Deviation: "Welch SE" in rule 1 was computed as a one-sample SE of the per-seed lean (vs zero).
Independent review (rule 9) reproduced every number from the raw trials and corrected this wording.
What it does not rule out: only evoked DP1m firing was matched (within 9%; rest firing and spike
timing were not); one level, 2 s; DNa02 counts are small (0-6 spikes); a combination of small
asymmetries; the lean in "both" may depend on both sides together. The remaining CB0683 gap (0.65-0.75 with DP1m matched) is consistent
with its inhibitory partner CB3065 (male map: 2 left, 1 right; the mirrored cell's feedback all
runs through the single right cell) - untested. Held-still fly, constant smell.
