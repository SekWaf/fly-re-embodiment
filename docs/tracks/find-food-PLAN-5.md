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

## Result (judged 2026-11-29 14:10): NOT MET, 0 of 8 ate (full4 without the stop: 2 of 8)

met5 = false. Foods found 0 (full4: 5).

| seed | closest to food 0 after 3 s (mm) | in odor (>0.1) | stop on (s) | foot on sugar | mouth to sugar centre while stopped (mm) | path (mm) |
|---|---|---|---|---|---|---|
| 990 | 2.8 | 5% | 0 | - | - | 125 |
| 991 | 2.0 | 20% | 26.5 | right middle | 2.0-2.2 | 32 |
| 992 | 1.9 | 9% | 26.4 | left middle | 2.1-2.2 | 32 |
| 993 | 3.7 | 3% | 0 | - | - | 124 |
| 994 | 1.5 | 32% | 20.5 | left front | 1.5 | 52 |
| 995 | 3.6 | 4% | 0 | - | - | 125 |
| 996 | 2.4 | 20% | 0 | - | - | 125 |
| 997 | 1.0 | 95% | 26.2 | right front | 0.95-0.97 | 33 |

(Closest approach and odor share by the scratch table script, measured from the body centre; the
same script on full4 gives the same 4 seeds without any foot contact.) The stop works as built:
in 4 trials a foot stepped on the sugar and the fly stopped there for 20-26 s of the 30 s. But in
every one of them the mouth was off the sugar (patch radius 0.8 mm; mouth 0.15-1.4 mm outside the
edge), and the fly never moved its mouth onto it: at x0.15 drive it barely turns or steps, and each
new foot contact restarts the 0.5 s hold. Seeds 994 and 997 had eaten in full4 because the mouth
crossed the sugar while walking; with the stop, the front foot reaches the sugar first and the fly
stops just short. In 2 trials the foot was a middle leg (the fly walked past the side of the patch).
The other 4 trials never stepped on the sugar (same paths as full4 up to the first contact).
Reading: a real fly that feels sugar with a leg does not freeze with its mouth off the food; what
it does next (proboscis extension, turning toward the stimulated leg, local search) is missing.
Literature check started (docs/tracks/leg-sugar-behaviour-lit.md).
