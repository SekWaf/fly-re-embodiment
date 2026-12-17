# Does the stronger side win when the smell difference reaches the receptors? (MaleCNS, mirrored CB0683), plan

Written 2026-12-06 09:30 PT before any run (AGENTS.md "Unbiased tests").

## Why
At base level 0.17 the brain turned left on average at every left:right ratio 3:1..1:3
(`smell-balance-point-PLAN.md`), but a 3x level difference reached the receptors as only ~9% more
firing. The receptor model alone (no brain, 2 s mean, DM1 type) gives 36 Hz at 0.044, 43 Hz at
0.088, about 48 Hz at 0.132 and 50 Hz at 0.17: lower base levels let a level ratio arrive as a
larger receptor difference.

## Arms (one factor: left/right level at a lower base)
Mirrored model (defaults), still fly, 2 s, fresh seeds 49-64. Pairs (left:right): 0:0,
0.044:0.044, 0.044:0.088, 0.088:0.044, 0.044:0.132, 0.132:0.044, 0:0.132, 0.132:0.

## Input check
Receptor firing per side per arm (must rise with level on the raised side by at least 15% at 3x).

## Measure and rules, fixed now
Turn signal = left DNa02 - right DNa02 minus the none arm, mean +/- SE (16 seeds).
Steers toward the stronger side: at 3x, right-stronger gives signal < -2 SE AND left-stronger
gives signal > +2 SE. Against: at 3x right-stronger, signal > +2 SE (still turns left).
Also reported: one-sided 0.132 arms (does each side answer alone at this level?), CB0683 per side.

## What it cannot show
Held still, constant smell, one odor; small DNa02 counts (floor effects); the receptor model's
compression is set by hand-set parameters (half-maximal concentration), which this does not test.

## Result (09:45 PT, seeds 49-64, `scripts/balance_point_score.py runs/low-balance 0.044`)
Replicate checks identical in all three runs. Input check passes: at 3x the raised side's
receptors fire about 20% more (right 39,296 -> 46,859; left 28,636 -> 34,747).

| left : right | turn signal (mean +/- SE) | turns | DNa02 L / R | CB0683 L / R |
|---|---|---|---|---|
| 0.132 : 0 (left only) | 4.88 +/- 0.66 | left | 4.7 / 0.0 | 64.8 / 0.4 |
| 0.132 : 0.044 | 7.81 +/- 0.73 | left | 7.9 / 0.2 | 73.2 / 21.6 |
| 0.088 : 0.044 | 6.25 +/- 0.52 | left | 6.5 / 0.4 | 64.1 / 21.2 |
| 0.044 : 0.044 | 3.06 +/- 0.49 | left | 3.5 / 0.6 | 40.7 / 18.6 |
| 0.044 : 0.088 | 1.94 +/- 0.45 | left | 2.6 / 0.8 | 48.8 / 31.1 |
| 0.044 : 0.132 | 1.69 +/- 0.50 | left | 2.5 / 1.0 | 51.4 / 36.1 |
| 0 : 0.132 (right only) | -2.25 +/- 0.36 | right | 0.1 / 2.6 | 2.1 / 31.6 |

Verdict by the pre-set rules: AGAINST (right 3x stronger still turns left, +1.69, above 2 SE).
Unlike at base 0.17, the signal changes with the mix: it falls modestly as right smell rises at
fixed left 0.044 (paired vs equal: right 2x -1.13 +/- 0.51, right 3x -1.38 +/- 0.54, about
2.5 SE, n=16, uncorrected) and rises strongly as left smell rises (+4.75 at left 3x), so the
response is asymmetric around a left offset (+3.1 at equal smell). This is not shown to be a
left/right comparison: adding right smell 0.044 to left 0.132 raised the signal (4.88 -> 7.81),
which also fits a left-biased sum of both inputs. At equal level the right receptors fire more
than the left (39,296 vs 28,636, more right receptor cells in the male map) and the fly still
turns left, so the offset is not in the receptor input. The only right-turning arm tested was
right smell alone (-2.25 vs +4.88 for left alone); left 0 with weaker right smell was not run.
Independent review (rule 9) reproduced every number from the raw trials and set this wording.
What it cannot show: same as the plan; in addition, in the walking fly the antennae are a few
hundred microns apart, so real left/right differences are usually much smaller than 3x
(UNVERIFIED, not looked up), which this left offset would swamp.
