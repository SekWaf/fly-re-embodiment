# Held-still wind × smell assay (PLAN)

**FROZEN 2026-12-07 18:15 PT.** Owner answered D-FLY-4 option D: "Yes, sweep 5/15/40". The sweep (5, 15, 40 Hz, hand-set) is run as written below; nothing else changed after this line. Model defaults keep wind off (D-FLY-3) until results are reviewed and the owner decides.

## Question and gain

At the arena wind speed of 0.040 m/s, does bilateral odour strengthen the model's upwind yaw command, with the command reversing when wind switches sides?

- Single-gain plan: **GAIN_HZ**, chosen by the owner. This is peak added external Poisson drive in spikes/s per selected Johnston's-organ (JO) C/E cell at that cell's preferred bearing, shared across zones and sides.
- Optional owner-approved sweep: **5, 15, 40 Hz**, all hand-set. Run the complete matched design at each gain, score each separately and report all three. A gain picked after viewing the sweep is exploratory and requires a separate preregistered confirmation on untouched seeds.
- The advisor's anchors describe antennal deflection (~2° frontal at 0.11 m/s), zone-E population fluorescence (~0.28 and ~0.47 at 0.01 and 0.05 m/s), and measured recruitment polarity. They supply no absolute per-cell spike gain. The fixed-speed assay reuses the existing hand-set ±45° rectified-cosine encoder. Speed labels the gain and does not rescale it in code. See `runs/orchestra/astra-answer-2.md` §§3–4 and `astra-answer-3.md` §3.

## Matched arms

Use the pinned `runs/hungry-pilot/active-24001/manifest.json` with current approved CB0683 and antenna humidity/heat fixes, measured ORNs, 24-hour hunger, and the measured DNa01/DNa02 decoder. No diagnostic rewiring. Each arm starts from the same initial brain state and fresh ORN adaptation and decoder state. Use matched development seeds **121–128**, 2.00 s and 100 × 20 ms windows per trial. The two workers get seeds 121–124 and 125–128. Every seed receives all ten conditions at each gain, for n=8 matched seeds and 80 scored trials per gain.

Cross bilateral odour (0/0 or 0.044/0.044) with the five wind layouts below. Head and thorax stay fixed and aligned, heading 0°. There is no food target or moving body. The four equally represented layouts place the upwind source left, right, ahead and behind. For every contrast, hold the other factor fixed. Wind off supplies zero external wind drive while keeping the same brain and ORN path. Odour off retains spontaneous ORN input.

| Wind from | Bearing | JO groups receiving external wind drive |
| --- | ---: | --- |
| Off | — | None |
| Left | +90° | C left, E right |
| Right | −90° | C right, E left |
| Front | 0° | E left, E right |
| Rear | 180° | C left, C right |

Each active group gets GAIN_HZ/√2 per cell at these bearings. Expected pinned annotation counts are C left/right 46/22 and E left/right 157/110. Identical per-cell drive on mirror arms therefore gives different side totals. Front/rear are symmetric in external drive per cell. Report their yaw as controls without a separate yaw threshold.

## Input gate before yaw scoring

- Verify stimulus routing and rates against the table for each trial. Record commanded Hz and actual spikes for every selected JO cell with IDs, group totals, and spikes per cell over 2 s by zone/side. Report mean, sample SD and n across seeds, including the per-cell results. Actual spikes can include network feedback.
- At each odour level and for each active group, the mean paired difference in observed spikes per cell must be positive and greater than its sample SD against both wind off and the reflected/opposite bearing where that group is inactive (left/right or front/rear). This checks mirrored recruitment on each antenna despite unequal cell counts. Nonzero inactive group counts alone are compatible with endogenous activity.
- For each bearing, verify on both sides that the supplied ORN rate integral and actual spikes per driven cell increase with odour by more than the SD of the paired seed difference. Report ORN side totals, cell counts and per-cell means and SDs. The gate does not require equal absolute ORN totals.
- Repeat the odour-on left-wind trial for each worker's first seed at each gain, comparing all neuron counts and the full yaw trace exactly. The repeat is excluded from n. A missing trial, failed repeat, mixed model provenance or failed input gate leaves that gain uninterpretable.

## Output and pass rule

Use the arithmetic mean of all 100 windows of measured DNa01/DNa02 decoded yaw in °/s, positive left. Report every arm's mean, sample seed SD and n. For each seed compute half-differences separately at the two odour levels, then pair their difference as `(yaw_left,on − yaw_right,on)/2 − (yaw_left,off − yaw_right,off)/2`.

Pass only when all three strict comparisons hold on all eight matched development seeds after the input gate:

1. Mean left-wind yaw with odour > its seed SD.
2. Mean right-wind yaw with odour < the negative of its seed SD.
3. Mean paired increase in half-difference with odour > its paired seed SD.

A fixed lean, reversal below noise, equal directional contrast without odour, or weaker directional contrast with odour counts against the idea when the input gate passes. Report all criterion values and spread. Record any changes made after results as deviations. Hold confirmation seeds for a separately planned final test. An independent agent must review this plan and the saved results against AGENTS.md before reporting a cause or success.

This assay can establish a held-still command within this model, gain and exposure. It cannot show walking, source finding, a measured receptor gain, generalization to other wind speeds or transient plumes, or which intervening cells caused the yaw.

## Orchestrator note (2026-12-07 06:15 PT, before any run)
Left/right wind-cell counts are unequal in the male map: JO-C 46 left / 22 right, JO-E 157 left / 110 right
(FlyWire female: JO-C 56 / 40, JO-E 173 / 164). Totals: 203 left vs 132 right. Lateral wind recruits cells on both antennae, so the totals
alone do not predict a steering bias (advisor); the mirrored wind arms (left vs right) will show any bias; whether to even out the count (e.g. per-side total matched) is the owner's
call and is not part of this draft.

## Plan review (2026-12-07 18:15 PT, independent agent, before any result)
Verdict: continue; no fatal or fix-before-scoring bug. Wind from the left drives left C and right E (ipsilateral C,
contralateral E), front = E both, rear = C both; yaw positive = left. Notes for scoring: the "all eight seeds" wording
is coded as mean across 8 seeds vs seed SD; three gains are scored without multiplicity correction (a pass at one gain
only is reported as such); a fixed lean from the 203 vs 132 wind-cell totals cancels in the half-difference
(criterion 3), so criteria 1-2 alone could pass on a lean; if both signs come out reversed, report it (a dataset
left/right flip would show that way).

## Note (2026-12-07 18:35 PT, during the sweep)
Owner: "Use the better wind speed" -> the arena plume wind is now 150 mm/s (Demir et al. 2020), was 40 mm/s. This
held-still sweep has no plume and the gain is not speed-scaled in code, so the running sweep is unaffected; its gain
values should now be read as "at the arena wind" (zone-E population responses measured at 0.05 and 0.5 m/s are
similar, ~0.47 vs ~0.52 dF/F, Yorozu et al. 2009 Fig. 5b as read by the advisor; UNVERIFIED by me).

## Result (2026-12-07 20:44 PT; independent review 20:46: result stands, scorer reproduced exactly)
Results: runs/wind-still/results.7i2JGNvn/score.json. Picture: docs/results/2026-12-07-wind-still-sweep.png.
All three gains FAIL; input checks 52/52 pass at each gain; repeat trials identical. Yaw deg/s, mean (SD), n=8 seeds,
+ = left:

| gain | smell | off | left | right | front | rear | half-diff (L-R)/2 | smell increase |
|---|---|---|---|---|---|---|---|---|
| 5 | 0 | -0.81 (2.30) | 0.00 (0.00) | -2.65 (4.54) | -7.18 (5.41) | -0.63 (1.16) | 1.33 (2.27) | |
| 5 | 0.044 | 6.75 (7.14) | 4.21 (4.87) | -2.37 (7.68) | -6.35 (7.02) | 6.19 (3.54) | 3.29 (3.29) | 1.97 (3.57) |
| 15 | 0 | -0.81 (2.30) | 0.57 (5.71) | -4.50 (6.63) | -3.00 (4.14) | -0.65 (2.44) | 2.53 (4.45) | |
| 15 | 0.044 | 6.75 (7.14) | 5.78 (6.02) | -3.02 (3.18) | -0.23 (3.71) | 9.57 (4.75) | 4.40 (2.99) | 1.87 (2.55) |
| 40 | 0 | -0.81 (2.30) | -3.57 (5.89) | -0.31 (1.83) | -0.25 (0.71) | 3.18 (4.99) | -1.63 (2.61) | |
| 40 | 0.044 | 6.75 (7.14) | 3.49 (6.92) | -0.88 (0.95) | -0.25 (0.71) | 6.82 (4.51) | 2.18 (3.52) | 3.81 (5.69) |

No criterion met at any gain. Left-wind means are not beyond SD; right-wind means are negative but not beyond SD; the
smell increase is within paired SD. No consistent turn either way: 5 of 6 half-differences point the right way but all are within SD (largest
~1.3 SD). The food-smell, no-wind arm averages +6.75 (SD 7.14), within noise. Turn cells are nearly silent in many
trials (e.g. 40 Hz front: DNa01/DNa02 0-1 spikes in 2 s), a possible floor effect. Exploratory, not a criterion: at 15 Hz with smell the half-difference
4.40 (SD 2.99) exceeds its SD; with three gains and no correction this is not evidence.
