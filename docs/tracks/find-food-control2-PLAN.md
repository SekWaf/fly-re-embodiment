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
