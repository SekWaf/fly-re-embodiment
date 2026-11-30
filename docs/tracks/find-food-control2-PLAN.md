# Smell controls for the passing food-test version (written before running, 2026-11-30 05:30)

Why: full10 (candidate + measured smell input) ate in 9 of 16 trials on seeds 1400-1415
(runs/find-food-confirm2/PLAN.md, MET). Independent review (Astra, 2026-11-29) asked for an
odor-blind control: the sugar is 8-21 mm from the start and the default loop also ate once, so we
must show the meals come from smelling the food, not from walking into it. A second control asks
whether the fly uses the left/right difference between its antennae or only "smell present" plus
wind (the compass model steers upwind when odor is present).

## Arms (study "control2", same scene, seeds and 30 s as confirm2: sugar radius 1.5 mm)
- blind10: full10, but both antennae get zero odor (the receptors still fire at rest; wind is
  still felt).
- same10: full10, but both antennae get the mean of the two (no left/right difference).
Reference: full10 from runs/find-food-confirm2 (same settings, checked by the scorer).

## Judged once (`find_food_test.py --study control2 summary`), only if every run is complete
- smell_needed: TRUE if blind10 eats in at most 3 of 16 (full10 9 of 16; 9 vs 3 is one-sided
  Fisher p = 0.033).
- smell_sides_needed: TRUE if same10 eats in at most 3 of 16.
- Predictions written now: smell_needed TRUE (blind10 0-2 of 16, like default's 1 of 16).
  smell_sides_needed FALSE: steering toward the food in this loop is mostly upwind steering from
  "odor present" plus wind, so same10 eats about as often as full10 (5-10 of 16).
Reported, not judged: foot on sugar, mouth on sugar, foods eaten, closest head approach to the
first food and when the head first came within 4 mm (scripts/food_approach_stats.py).

## Result (judged once, 2026-11-30 08:20; all 32 runs complete, none failed)
`summary --study control2`: **smell_needed TRUE, smell_sides_needed FALSE** (both as predicted).

| arm | ate (of 16) | head within 4 mm of food 1 | first came within 4 mm (s) | of those reached feeding reach | closest head approach, median (mm) |
|---|---|---|---|---|---|
| full10 (confirm2) | 9 | 12 | 2.5-3.2 (two later) | 9 (0.75) | 2.5 |
| blind10, no smell | 3 | 9 | 2.6-3.4 (two later) | 3 (0.33) | 3.7 |
| same10, no left/right difference | 10 | 12 | 2.3-3.1 | 10 (0.83) | 2.3 |

- Without smell the fly eats in 3 of 16 instead of 9: smell is needed for the meals.
- Without a left/right difference it eats in 10 of 16: the fly does not need to compare its
  antennae here; "odor present" plus wind is enough.
- Caveat found by this control: even without smell the head comes within 4 mm of the first sugar
  in 9 of 16 trials, about as early as with smell. The fly starts at the origin facing +x and the
  first sugar is at (12, 6) mm, 27 deg to the left and 13 mm away: walking roughly straight
  ahead brings it close. So this scene tests mainly the last few millimetres (homing in and
  stopping on the sugar), not finding the food from afar. Smell's measurable effect here: blind
  flies that came within 4 mm reached feeding reach in 3 of 9, flies with smell in 9-10 of 12.
- Blind and same10 runs also had 2 trials each stuck on sugar without eating; no miscounted meals.

## Correction (2026-11-30 09:30): meals were counted without the mouth on the sugar
Every arm here used the "measured feeding reach" rule, which let the mouth count as on the sugar
with the labellum tip up to 1 mm outside it (runs/find-food-confirm2/PLAN.md, correction 2).
Meals with the tip actually inside the sugar: blind10 0 of 16, same10 2 of 16 (1406, 1414),
full10 0 of 16. So the smell controls do not show that smell gets the mouth onto the sugar; they
show only that smell brings the head near it (closest approach median 2.5 mm with smell, 3.7 mm
without). smell_needed and smell_sides_needed are WITHDRAWN as tests of eating.
