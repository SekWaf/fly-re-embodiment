# Whole food test on new fresh seeds: real-size sugar patches, and the measured smell input (written before running, 2026-11-29 22:50)

Why: owner 2026-11-29 "Yes, do both" (real-size sugar, and real smell adaptation, then confirm on
new seeds). Diagnostics on seeds 1300-1307 (runs/find-food-diag/PLAN.md): with sugar patches the
size of the real assay the candidate ate in 5 of 8 (2 of 8 before); with strong odor scaled to
mid-range 4 of 8.

Checked after those diagnostics, before writing this plan (scripts/smell_contrast_replay.py,
runs are deterministic):
- Real-size patches: the paths are identical to the old candidate's until the head first comes
  within about 3 mm of a patch, and differ only after that. The gain is mechanical (near passes
  become foot contacts), not chance.
- Odor scaled to mid-range: that setting acted only 1-7% of the time, but each path split right
  after its first action (0.04-0.08 s later), after which the trial is effectively a different
  trial. So 4 of 8 cannot be told apart from a reshuffle (the always-hungry version also
  reshuffled which seeds ate, 2 of 8). The earlier reading "saturating smell input costs meals" is
  not supported.
- Replaying the recorded odor through the encoders: within 2 mm of the food the current input
  gives a left/right difference of about 5.0 Hz and the higher side is the food side in 100% of
  samples; the measured receptor input with adaptation (orn.py, DM1) gives 1.8 Hz and 87%; at
  2-4 mm 4.7 vs 2.2 Hz, 96% vs 98%. The measured adaptation compresses the input, it does not
  restore a lost difference.

Real-fly facts for the adaptation (helper read, 2026-11-29; numbers through a summariser, spot-
check before relying on them): Gorur-Shandilya et al. 2017 eLife (full text): transduction gain
falls with the mean stimulus with exponent about -1 (Weber), mean over the preceding ~300 ms;
spiking gain largely unchanged over a 10-fold mean change. Cafaro 2016 Physiol Rep (full text):
projection neurons encode contrast; background responses mostly plateau within 5 s. Alvarez-
Salvado et al. 2018 eLife (full text): walking flies' odor responses fit by adaptive compression
C = odor / (odor + kd + A), A following odor with a time constant of 9.8 s. Nagel & Wilson 2011,
Martelli et al. 2013, Gaudry et al. 2013: abstracts only, UNVERIFIED.

The model already has this adaptation as a measured part: the measured smell input
(orn.OrnSense: every receptor type's measured response to vinegar, with filtering, divisive gain
control and slow adaptation; measured antennal lobe with gap junctions; scripts/odor_dn_trace.py
MEASURED). It gave the real one-antenna DNa02 see-saw (fictive-odor PLAN-measured, MET 4/4) and
about the same upwind rise in the wind tunnel as the current input (runs/tunnel-cxm, NOT MET on
the full yardstick). So nothing new is built for adaptation; it is tested in the food test.

## Scene and arms
Study "confirm2" (scripts/find_food_test.py --study confirm2): scene, brain and 30 s as all whole
food tests, except the sugar patches have radius 1.5 mm (the real assay's, Corrales-Carvajal et al.
2016; was 0.8 mm hand-set) for every arm. Odor source and positions unchanged. Every arm records
which feet stand on the food (changes nothing). NEW seeds 1400-1415 (16, never run before; 16
instead of 8 because any change reshuffles a trial, so 8 trials are too few to judge).
- default: the loop as it is (control);
- full8 (candidate): measured steering, compass model, pivot search, real walking speed, foot-on-
  sugar stop, movable proboscis extended by a foot on sugar, measured feeding reach;
- full10: full8 + the measured smell input (MEASURED above).

## Judged once (summary --study confirm2), only if every planned run is complete
- met8: MET if full8 eats in >= 8 of 16 trials and in more trials than default.
- met10: MET if full10 eats in >= 8 of 16 trials and in more trials than default.
- Measured smell "helps" if full10 eats in at least 3 more trials than full8, "hurts" if at least
  3 fewer, otherwise "no clear difference". Prediction written now (from the replay): no clear
  difference or hurts.
Reported, not judged: trials with a foot on sugar, mouth on sugar, ate, foods found, first meal
time, time in odor, closest approach.

## Result (judged once, 2026-11-30 04:30; all 48 runs complete, none failed)
`summary --study confirm2`: **met8 NOT MET, met10 MET.**

| arm | ate (of 16) | mouth on sugar | foot on sugar | foods eaten | head within 4 mm of food 1 | of those reached feeding reach |
|---|---|---|---|---|---|---|
| default | 1 | 1 | 7 | 2 (3 counted, see correction) | 9 | 7 (0.78) |
| full8 | 7 | 7 | 9 | 7 | 14 | 7 (0.50) |
| full10 (full8 + measured smell input) | 9 | 9 | 9 | 9 (11 counted, see correction) | 12 | 9 (0.75) |

Real flies (Corrales-Carvajal 2016, no wind, 30 s): 0.57 reach feeding reach after the head comes
within 4 mm. Distances: head centre for full8/full10, antenna midpoint for default (head not
recorded there). First meals 3.1-7.2 s (full10), 3.5-3.8 s (full8). Each meal lasts 0.4 s in the
scene, then the next food becomes the target.

- met10 MET: the candidate with the measured smell input eats in 9 of 16 (default 1 of 16).
- met8 NOT MET: 7 of 16, one short of the pass mark.
- Measured smell vs full8: +2 trials, "no clear difference" by the rule written before running
  (prediction: no clear difference or hurts; held). With chaotic trials 9 vs 7 is not evidence that
  the measured input helps; it is evidence that it does not hurt.
- Stuck on sugar came back on new seeds: full8 1407 and 1412 stood still for about 25 s from 5 s
  with the left middle foot on sugar and the head centre 2.8-3.0 mm from the food centre
  (1.3-1.5 mm outside the patch edge, feeding reach 1 mm), and never ate. full10: 0 of 16. The
  real-size patch made this rarer (on seeds 1300-1307 it was 2 of 8), not impossible.
- The other failures (full8 and full10, 14 trials): the head came within 3.0-5.4 mm of the first
  food centre, passed it and walked on; afterwards in odor 0-3% of the time in 10 of 14 (up to 39%
  in the rest), as in the earlier diagnosis
  (docs/tracks/walking-plume-lit.md, docs/tracks/odor-offset-lit.md).

## Checked after judging (not part of the verdict)
Real flies that stop for 1 s or more with the head just out of feeding reach of a sugar patch
(2.5-3.5 mm from its centre; Corrales-Carvajal 2016 tracks, 3363 stops): median stop 2.8 s, 3%
longer than 25 s; 56% then reach feeding distance within 30 s (body moves about 0.7 mm), 36% walk
away first. Our two stuck trials stood for 25 s. docs/tracks/real-stop-outside-reach.md.

## Correction (2026-11-30, after judging): foods eaten was overcounted
A meal right after another meal was counted with the next sugar 11-14 mm away: default 1412 at
5.02 s, full10 1401 at 4.94 s and 1411 at 4.30 s, each 0.02 s after the previous meal ended. The
brain's eat signal outlasts a meal by a few steps; when a meal ends the next sugar becomes the
target and the leftover signal started a "meal" there with nothing under the mouth (the fly
stood still for 0.4 s). Corrected foods eaten: default 2, full8 7, full10 9 (not 3, 7, 11). The
verdicts count trials that ate (first meals), which are all genuine (head 1.3-2.5 mm from the
sugar centre, mouth on it the step before), so met8 and met10 are unchanged. Every one of the 40
genuine meals in all food tests had the mouth on that sugar in the step before; the loop will
require that from the next runs (not changed while the control batch runs).

## Correction 2 (2026-11-30 09:30): most meals were counted without the mouth on the sugar
The owner saw in the video (seed 1411) that the mouth was not on the first sugar when the fly
"ate". Checked every meal (scripts/meal_mouth_audit.py): the "measured feeding reach" rule (mouth
counts as on the food when the proboscis is extended and the HEAD CENTRE is within 1 mm of the
patch edge) let the labellum taste sugar while the labellum tip was up to 1 mm outside the sugar
and about 0.3 mm above the ground. In 1411 the tip was 2.31 mm from the centre (0.8 mm outside
the 1.5 mm edge). Meals with the labellum tip actually inside the sugar during the meal's first
0.4 s: default 1 trial (unchanged, it has no reach rule), full8 3 trials (1400, 1410, 1411),
full10 0 trials. So met10 ("9 of 16") rested entirely on the reach rule and is WITHDRAWN; met8 was
already not met. Without the rule the brain would not have tasted sugar in the other trials, so
these real-contact counts are approximate (the paths would differ), but no trial would gain a
meal.
Why the rule was wrong: the 1 mm came from how Corrales-Carvajal et al. 2016 classified feeding
from tracked head centroids (the dataset's 2.5 mm "feeding radius"), not from how far a mouth
reaches. In the published flybody model (scripts/flybody_proboscis_reach.py) the fully extended
labellum lies only about 0.2 mm in front of the head centre and about 0.9 mm below it; in our body
about 0.1 mm in front. A mouth cannot reach sugar 1 mm away. From now on a meal needs the labellum
tip inside the sugar (no head-centre reach rule).
