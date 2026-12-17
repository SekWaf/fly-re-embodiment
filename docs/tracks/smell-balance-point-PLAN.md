# How much stronger must right-side smell be before the right turn cell wins? (MaleCNS, mirrored CB0683), plan

Written 2026-12-06 08:40 PT before any run (AGENTS.md "Unbiased tests").

## Why
With equal smell on both antennae only the left turn cell (DNa02) fires (lean about 4-5 spikes
in 2 s), and evening out the DP1m receptors did not change that (`dp1m-balance-PLAN.md`). To
steer toward food the brain must turn toward the antenna that smells more. This measures how
large a left/right smell difference the current model needs to turn right, and, mirrored, to
turn left. A symmetric brain would switch sides at a ratio of 1.

## Arms (one factor: the left/right smell ratio)
Mirrored model (defaults), still fly, 2 s, fresh seeds 33-48 (never used before).
Base level 0.17. Smell pairs (left:right): 0:0 (none), 0.17:0.17, and stronger right
0.17:0.2125 (x1.25), 0.17:0.255 (x1.5), 0.17:0.34 (x2), 0.17:0.51 (x3); mirrored, stronger left
0.2125:0.17, 0.255:0.17, 0.34:0.17, 0.51:0.17.

## Input check
Receptor firing per side rises with its level (reported per arm), and the DM1/VA2 relays.

## Measure, fixed now
Per arm: turn signal = left DNa02 - right DNa02 (minus the none arm), mean and SE over 16 seeds.
Balance point (right side) = the smallest right/left ratio at which the signal is below zero by
more than 2 SE; same for the left side (signal above zero by more than 2 SE).
Pass (brain steers toward the stronger side within the tested range): both balance points exist
and the right one is at most 2x. Against (left bias dominates): the signal stays above zero at
right x3.

## What it cannot show
Held-still fly, constant smell, one odor (vinegar components) at one base level; walking, wind
and plume timing are absent. A balance point is not a cause; it measures the size of the bias.

## Result (09:10 PT, seeds 33-48, `scripts/balance_point_score.py`, runs/balance-point/summary.json)
Replicate checks identical in all three runs. Turn signal = left DNa02 - right DNa02 minus the
no-smell arm, mean +/- SE over 16 seeds.

| left : right level | right/left | turn signal | turns | DNa02 L / R | CB0683 L / R |
|---|---|---|---|---|---|
| 0.51 : 0.17 | 0.33 | 5.31 +/- 0.63 | left | 5.6 / 0.2 | 95.9 / 45.5 |
| 0.34 : 0.17 | 0.50 | 5.25 +/- 0.51 | left | 5.5 / 0.1 | 92.8 / 44.2 |
| 0.255 : 0.17 | 0.67 | 4.94 +/- 0.81 | left | 5.6 / 0.5 | 89.5 / 45.1 |
| 0.2125 : 0.17 | 0.80 | 4.88 +/- 0.65 | left | 5.1 / 0.1 | 88.0 / 44.4 |
| 0.17 : 0.17 | 1.00 | 4.56 +/- 0.64 | left | 5.0 / 0.3 | 82.6 / 43.4 |
| 0.17 : 0.2125 | 1.25 | 5.12 +/- 0.66 | left | 5.7 / 0.4 | 86.2 / 46.9 |
| 0.17 : 0.255 | 1.50 | 4.38 +/- 0.77 | left | 4.8 / 0.2 | 85.2 / 47.1 |
| 0.17 : 0.34 | 2.00 | 5.12 +/- 0.64 | left | 5.4 / 0.1 | 85.9 / 51.4 |
| 0.17 : 0.51 | 3.00 | 4.38 +/- 0.45 | left | 4.9 / 0.4 | 87.8 / 53.5 |

Verdict by the pre-set rules: AGAINST (on average still turns left with the right side 3x
stronger; no right balance point in range). No change in the turn signal larger than about 1 spike
was detected across ratios (4.4-5.3 in every arm, SE 0.45-0.81); single runs vary (some show 0
left spikes).
Input check (rule 4): tripling one side's level raises that side's receptor firing only about 8-9%
(left receptors 35,700 -> 39,007; right 48,184 -> 52,281); the input does reach CB0683 (right
43 -> 53 spikes). Inference, not tested: at this base level the receptors are near their ceiling,
so large concentration ratios arrive as small differences; only one base level was run, so
receptor saturation is not separated from the brain's own wiring.
Hypothesis suggested (not shown): together with the earlier still-fly test (level 0.044, a null
result: no clear side response), the turn cells may act like a switch, any smell on the left
antenna turning left regardless of the right side, and right turns only when the left smells
nothing.
Caveats from the independent review (rule 9; it reproduced every number from the raw trials):
the receptor cells themselves are asymmetric in the male map (883 left, 1343 right), so ratio 1 is
not a symmetry test; the readout is one cell per side with about 5 spikes and the right DNa02 near
zero, so a floor effect could hide a right-side response; "left DNa02 minus right = left turn"
follows the steering study the model uses (Rayshubskiy et al.), not checked here for this setup.
What it cannot show: behaviour at unsaturated base levels (between 0.044 and 0.17), whether the
hand-set half-maximal concentration of the receptor model sets the ceiling, other odors,
walking and plume timing, and why the left lean exists.
