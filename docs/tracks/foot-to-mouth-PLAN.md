# Short test: foot on the sugar -> mouth on the sugar -> eating (written before running, 2026-11-29 15:45)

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
