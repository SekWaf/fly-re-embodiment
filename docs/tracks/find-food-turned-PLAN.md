# Food test with the first sugar to the side, smell vs no smell (written before running, 2026-11-30 08:55)

Why: the smell controls (runs/find-food-control2/PLAN.md) showed that in the usual scene the
first sugar lies 27 deg off the start heading, 13 mm away, so a fly that walks roughly straight
ahead comes within 4 mm of it even without smell (9 of 16). That scene tests mainly the last few
millimetres. Here the whole scene (sugars, wind, plume) is turned about the start so the first
sugar lies 90 deg to the left (even seeds) or right (odd seeds) of the start heading, same
distances; the fly must turn to find it.

Dry run (runs/find-food-turned-dry, seeds 1490-1491, full10, not judged): both ate (9.0 s and
12.2 s); the fly walked forward, out of the odor within 2.5 s, then curved toward the sugar's
side and reached it; the odor gate of the compass model stayed mostly below 0.4 on the way.

## Arms (study "turned", NEW seeds 1500-1515, 30 s, sugar radius 1.5 mm)
- full10: the version that passed in confirm2 (candidate + measured smell input), with the
  fake-meal fix (a brain meal needs the labellum on that sugar; changes no genuine meal).
- blind10: the same without smell (both antennae get zero odor; wind still felt).

## Judged once (`find_food_test.py --study turned summary`), only if all 32 runs are complete
- met_turned: MET if full10 eats in >= 8 of 16 and in more trials than blind10.
- smell_finds: TRUE if full10 eats in more trials than blind10 with one-sided Fisher exact
  p < 0.05 (e.g. 8 vs 2, 6 vs 1).
- Predictions written now: full10 eats in 6-11 of 16, later than in the usual scene (median first
  meal 6-12 s instead of about 3.5 s); blind10 in 1-5 of 16 (wind alone may steer it partly);
  smell_finds TRUE; met_turned uncertain.
Reported, not judged: first meal times, closest head approach to the first sugar, time to come
within 4 mm, share of time in odor, trials stuck on sugar.

## Withdrawn before judging (2026-11-30 09:10)
Stopped after about 15 minutes, no run judged: the owner saw that meals were counted without the
mouth on the sugar (the head-centre reach rule; runs/find-food-confirm2/PLAN.md, correction 2).
To be re-planned with meals that need the labellum tip inside the sugar.
