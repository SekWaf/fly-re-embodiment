# Whole food test, fifth full arm: real walking speed + foot-on-sugar stop (written before running, 2026-11-29 13:40)

Why: runs/find-food PLAN-4 (NOT MET, 2 of 8). At the real walking speed the fly comes back to
within 0.1-3.7 mm of the sugar in every trial, but in 6 of 8 it circles without the mouth
touching it, and when the mouth crosses the sugar it is gone again before the brain decides to
eat. Real flies stop when a foot touches sugar: thoracic tarsal sweet neurons suppress walking
(Thoma et al. 2016 Nat Commun 7:10678); those neurons end in the nerve cord, which the brain data
does not contain. The owner approved the existing stand-in for this on 2026-11-29 ("Yes, turn it
on"), as the third labelled stand-in.

Arm full5: full4 (pivot search turns, base_drive 0.43) plus leg_sugar_brake = {factor 0.15,
hold_s 0.5} (the setting of runs/feed-brake and feed-brake2, scripts/feed_brake_test.py BRAKE),
sugar only. One code change made with it: the stop now also slows the search stand-in's pivot
legs (before, a search turn on sugar would have kept the outer legs at walking pace;
tests/test_pipeline.py test_leg_sugar_brake_also_slows_the_search_turn). Nothing else changed.
Same scene, SAME seeds 990-997; the default arm already run on them is the paired control (not
rerun).

Judged once (find_food_test.py summary, field met5): MET if full5 eats in >= 4 of 8 trials and
in more trials than the default arm (0 of 8).
Reported: foods found; first meal time; foot-on-sugar time; mouth-on-food steps; closest
approach to food 0 after 3 s; time in odor; path length.
