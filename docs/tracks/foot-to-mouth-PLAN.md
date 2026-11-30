# Short test: foot on the sugar -> mouth on the sugar -> eating (written before running, 2026-11-29 15:30)

Why: in food test 5 the fly stopped with a foot on the sugar and never ate (runs/find-food PLAN-5,
0 of 8). Owner direction 2026-11-29: before another full batch, a short test from foot contact to
feeding that tells whether the remaining problem is reach, alignment or the eat decision.

Setup (scripts/foot_to_mouth_test.py): the brain fly of food arm full6 (real walking speed, pivot
search, foot-on-sugar stop at the measured on-sugar speed) begins 3.5 mm from one sugar patch
(radius 0.8 mm), offset 0, 1.0 or 2.0 mm to the left; 4 s; seed 1200. Straight-walking geometry
(body only): offsets 0 and 1.0 put the left FRONT foot on the sugar first (mouth would pass
0.67 mm inside / 0.24 mm outside the edge); offset 2.0 the left MIDDLE foot (mouth 1.22 mm
outside). The brain steers by smell, so the real contact is read from the trace.
Arms: stop015 (food test 5's x0.15 stop: should reproduce the freeze), stop (x0.38 drive = the
measured 0.30 on-sugar speed), stop_mouth (plus the movable proboscis, brain-driven only),
stop_mouth_leg (plus the stand-in: a foot on sugar extends the proboscis, level 1, 0.5 s).

Exploratory (this picks the candidate; no pass rule). Recorded per trial: first foot on sugar
(time, which foot), stop time, first mouth contact, mouth-on-sugar time, closest mouth to the
patch edge, brain's proboscis extension, foot-triggered extension time, brain feeding spikes
before the meal, first meal. Each trial is classified: ate / mouth on sugar but the brain did not
decide to eat (eat decision) / foot on sugar but mouth never reached (reach or alignment) / never
touched.

## Result (2026-11-29 15:55, exploratory, no pass rule)

| sugar position | arm | first foot on sugar | mouth reached sugar | closest mouth to the sugar edge | ate |
|---|---|---|---|---|---|
| straight ahead (0) | stop015 | right front, 0.50 s | yes, 1.20 s | inside | 1.26 s |
| straight ahead (0) | stop | right front, 0.50 s | yes, 0.96 s | inside | 1.10 s |
| straight ahead (0) | stop_mouth | left front, 0.48 s | yes, 0.50 s | inside | 1.00 s |
| straight ahead (0) | stop_mouth_leg | left front, 0.48 s | yes, 0.50 s | inside | 0.92 s |
| 1.0 mm left | stop015 | left front, 0.38 s | no | 0.93 mm short | no |
| 1.0 mm left | stop | left front, 0.38 s | no | 0.62 mm short | no |
| 1.0 mm left | stop_mouth | left front, 0.38 s | no | 0.48 mm short | no |
| 1.0 mm left | stop_mouth_leg | left front, 0.38 s | no | 0.52 mm short | no |
| 2.0 mm left | stop015 | left front, 0.72 s | no | 1.03 mm short | no |
| 2.0 mm left | stop | left front, 0.72 s | no | 0.86 mm short | no |
| 2.0 mm left | stop_mouth | left middle, 0.86 s | no | 0.98 mm short | no |
| 2.0 mm left | stop_mouth_leg | left middle, 0.86 s | no | 0.98 mm short | no |

Reading:
- The eat decision works: whenever the mouth reached the sugar, the brain ate within 0.06-0.5 s
  (6-8 feeding motor-neuron spikes in the window before the meal), in all four arms.
- The failure is reach and alignment: with the sugar 1-2 mm to the side, a foot lands on it and
  the fly stops beside it with the mouth 0.5-1.0 mm outside the edge, in every arm. The stop holds
  for the rest of the 4 s because a foot keeps touching the sugar while the fly creeps along it.
- The movable proboscis does not close the gap: the brain extends it only after tasting sugar with
  the mouth (extension 0.75-0.84 only in the trials that ate); the foot-triggered extension was on
  for 2.3-3.6 s but the mouth stayed as far (0.52 vs 0.48 mm short), because this body's
  proboscis swings only straight down and 0.13 mm forward, cannot aim sideways, and the head
  cannot turn.
- The stop at the measured speed works for walking speed (on sugar 0.37-0.38 of off-sugar speed;
  real 0.30) but cuts turning to 0.32-0.38 of off-sugar turning (real about 0.7, Thoma 2016 Fig 6j);
  x0.15 gave 0.16 and 0.17. Near the sugar the brain's turn requests flip left and right (both
  antennae in similar odor), so the fly zig-zags (net 0.63 mm/s) instead of turning toward it.

## Correction (2026-11-29 16:40)

The "real" on-sugar numbers used here (walking 0.30 and turning about 0.7 of off-sugar, read by eye
from Thoma et al. 2016 Fig 6i-j) are most likely tracking noise, not movement. The paper tracks
frame to frame with errors of 0.108 mm (centroid) and 2.2 deg (body axis) and does not state its
frame rate; at 20 frames/s those errors alone give about 3.1 mm/s and 62 deg/s, the on-sugar values
read (docs/tracks/sugar-stop-search-lit.md). Its Fig 6c-d shows most flies on sugar not moving
within 1 s. So real flies on sugar most likely stand nearly still; the x0.38 stop is NOT a measured
setting, and the hand-made x0.15 was closer. After stopping, real flies lower the body and extend
the proboscis toward the touched spot (Thoma 2017 review; McKellar et al. 2020), and optogenetic
sweet-neuron activation gives stopping, then a local search (Corfas et al. 2019 Curr Biol 29:1660;
no leg-only line tested).
