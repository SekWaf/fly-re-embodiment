# How much does the turn cells' walking firing depend on the borrowed touch strength? Held still (PLAN)

Drafted 2026-12-08 21:15 PT, before any scored trial. Follows docs/tracks/leg-senses-PLAN.md Result (P1 holds: replayed
walking raised DNa02 from ~0 to 29 Hz; touch alone reproduced it at the borrowed scale). Its independent reviewer named
this the single most useful next test. Within owner decision D-FLY-7 A. Exploratory. Leg sensing stays off by default.

## Question
The front-leg touch input (SNta29) uses a 50-ms spike-rate train measured in one femur bristle (Tuthill & Wilson 2016,
peak 280 Hz), borrowed for the mapped bristles; its true strength in a walking fly is unknown. If DNa02's walking-rate
firing appears only near the borrowed scale, the main finding is fragile. If it appears over a wide range of scales, it
is robust to that uncertainty.

## Fixed settings (identical to leg-senses straight arm)
Male map defaults, held still, odour 0, wind off, no DNa02 drive, 3 s, straight replay (runs/leg-trace/straight.npz,
same 3 s window), hook/claw/club on at their frozen scales, seeds 169-180 (same seeds as leg-senses; each level is
compared within seed). Encoder frozen (src/fly_reembodiment/leg_senses.py at commit 9a68de6), except one multiplier.

## Arms per seed (5): touch scale k in {0, 0.1, 0.25, 0.5, 1.0}
k multiplies every bin of the touch train (rest stays 0). Only k changes. k = 0 equals leg-senses'
straight_hook_claw_club arm and k = 1 equals its straight arm: both must reproduce those results exactly (check).

## Measures
DNa02 (L+R)/2 Hz and L-R Hz per arm; SNta29 spikes per side (rule 4); AN03A008 Hz per side; yaw. n = 12, mean, SD, SE.

## Input checks (any failure: predictions "not readable")
(a) SNta29 spikes rise with k on both sides in >= 9/12 seeds for each consecutive pair of levels with k > 0 vs the level
below; k = 0 gives zero SNta29 spikes from the encoder. (b) Exact reproduction of leg-senses straight (k = 1) and
straight_hook_claw_club (k = 0), per seed. (c) Repeats identical (one per worker).
(d) Before scoring outputs, each window's encoder rates are verified independently against the frozen reference: each
mapped front-leg SNta29 rate equals k times its reference rate to rounding, all other rates unchanged; k = 0 gives zero
touch drive.

## Predictions (review fixes applied 2026-12-08 21:17 PT)
P1 (graded response among reduced doses): DNa02 (L+R)/2 Hz. For each adjacent pair among k = 0.1, 0.25 and 0.5,
subtract the lower-dose rate from the higher-dose rate within each seed. P1 passes if both contrasts have a mean greater
than their paired SD and each is positive in >= 9/12 seeds. Otherwise P1 fails. Five-level Spearman correlations are
reported descriptively.
P2 (walking-rate floor under fourfold attenuation): a dose qualifies if >= 9/12 seeds reach 6.1 Hz (the lowest of five
real walking recordings; a lower benchmark only) and its mean paired increase over k = 0 exceeds the SD of those
increases. "Robust to fourfold attenuation on this trace" if k = 0.25, 0.5 and 1 all qualify. Otherwise report which doses
qualify and whether crossings are nonmonotonic, and the smallest qualifying tested dose.
Descriptive: paired differences for every dose vs k = 0 (n, mean, SD, SE); the k whose mean is closest to the real
median 19.9 Hz; L-R and yaw at each k (no mirror arm here).

## Execution
Seeds 169-180 reused for matched exploration and exact endpoint reproduction; 181-192 stay reserved for a separately
frozen final test. Free RAM >= 18 GB before each worker. Post-result changes are labelled deviations. An independent
reviewer checks results against this plan before any success or causal claim.

## Cannot show
The real touch strength; whether bristle location is right; open-loop only; other leg sensor scales (fixed); a single
leg trace.

## Plan review (2026-12-08 21:14 PT, independent agent Astra 6.2 high, before any run)
Verdict on the draft: don't run. Fixes applied above: P1 now tests a graded response among reduced doses (the known
endpoints alone could make a rank correlation positive); P2 qualifies doses by a 9/12 per-seed floor plus a paired increase;
an independent encoder-rate check per window added; seed use and final-test reservation stated.

## Result (2026-12-08 21:44 PT; frozen scorer runs/leg-touch-sweep/score.json; independent review runs/orchestra/r6/answer-N-sweepresult.md re-scored from saved counts: numbers stand)
Input checks all pass (encoder windows match the frozen reference; k = 0 zero touch; SNta29 spikes rise at every step on
both sides 12/12; both endpoints reproduce the leg-senses arms exactly in 12/12 seeds; repeats identical).
DNa02 (L+R)/2, mean +/- SD, n = 12: k 0: 2.18 +/- 0.58; 0.1: 2.13 +/- 0.54; 0.25: 3.14 +/- 0.61; 0.5: 11.56 +/- 0.70; 1.0: 29.25 +/- 0.96.
P1 PASSES: 0.1->0.25 +1.01 +/- 0.63 Hz (11/12); 0.25->0.5 +8.42 +/- 1.01 (12/12).
P2 ROBUSTNESS CRITERION NOT MET: qualifying doses 0.5 and 1.0 only (12/12 seeds >= 6.1 Hz each); 0.1 and 0.25 0/12.
Smallest qualifying tested dose 0.5; no reversal. Closest to the real median 19.9 Hz among tested doses: 0.5.
Reviewer corrections applied in wording: the low doses are not shown equal to joint-sensors-only (the quarter-dose increase
is just below its SD); "threshold-like" only describes the steep rise between 0.25 and 0.5 (intermediate doses untested);
AN03A008 fired at 0.25 on the left in 12/12 seeds, right in 1/12; calling it the relay needs a block test; left > right at
every dose, descriptive.
Reading: on one replayed walking trace, the turn cells reach the lowest real walking rate only at half or full borrowed
touch strength; the main leg-senses result is sensitive to that borrowed setting, whose real value is unknown.
Picture: docs/results/2026-12-08-leg-touch-strength.png.
