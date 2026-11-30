# Whole food test, fourth full arm: real walking speed (written before running, 2026-11-29 10:25)

Why: runs/find-food PLAN-3 (NOT MET, 1 of 8, the same trial and meal time as the first full arm).
Looked at after judging: in the food scene the fly walks without stopping at about 12-13 mm/s
(path 348-400 mm in 30 s), because the scene's forward drive is hand-set to 1.0
(configs/food_brain.toml base_drive). The real flies of the yardstick study walk at a 6 mm/s
baseline (Alvarez-Salvado et al. 2018, Table 2), which the wind tunnel uses (base_drive 0.43,
tunnel_test.py BASE_DRIVE), and in which the brain fly passed the whole real-fly pattern
(runs/tunnel-cxpiv MET). In the food scene the search stand-in also hardly slows the fly (forward
drive 0.85-0.9 after odor loss), and the mouth crosses the sugar in 0.14 s, about as long as the
brain needs to decide to eat.

Arm full4: full3 (pivot search turns) with base_drive 0.43, the tunnel's real-speed setting.
Nothing else changed. No foot-on-sugar stop. Same scene, SAME seeds 990-997; the default arm
already run on them is the paired control (not rerun).

Judged once (find_food_test.py summary, field met4): MET if full4 eats in >= 4 of 8 trials and
in more trials than the default arm (0 of 8).
Reported: foods found; first meal time; mouth-on-food steps; closest approach to food 0 before
and after 3 s; share of time in odor; path length.

## Result (judged 2026-11-29 10:50): NOT MET, but the clearest improvement so far

full4 ate in 2 of 8 trials (needed 4): seed 994 found all three sugars (meals at 10.4, 16.3 and
16.7 s), seed 997 found two (4.2, 4.6 s). Foods found 5 in total (full3 1, full2 0, default 0).
met4 = false.

| seed | closest to food 0, first 3 s (mm) | after 3 s (mm) | time in odor | mouth-on-food steps | path (mm) |
|---|---|---|---|---|---|
| 990 | 4.4 | 2.8 | 9% | 0 | 125 |
| 991 | 2.7 | 1.9 | 11% | 0 | 124 |
| 992 | 3.0 | 0.7 | 17% | 1 | 122 |
| 993 | 4.3 | 3.7 | 5% | 0 | 124 |
| 994 | 6.2 | 0.1 | 37% | 61 | 69 |
| 995 | 4.9 | 3.6 | 6% | 0 | 125 |
| 996 | 5.6 | 2.4 | 30% | 0 | 125 |
| 997 | 3.8 | 0.6 | 15% | 27 | 136 |

At the real walking speed the fly stays near the food: after the first pass it comes back to
within 0.1-3.7 mm in every trial (full3: 2.9-25.9 mm, only one trial within 5 mm), and it is in
odor 5-37% of the time (full3 2-5%). In 6 of 8 trials it circles within a few mm without the
mouth touching the sugar. Not changed and still open: the foot-on-sugar stop (not approved);
odor masking the steering neurons at strong odor; the 6-glomerulus smell input.

## Correction (2026-11-30): two of the counted meals were not meals
A meal right after another meal was counted when the fly was far from the next food: 994's third
"meal" at 16.7 s began 0.02 s after the second ended, with the third sugar 11.8 mm away, and 997's
second "meal" at 4.6 s with the second sugar 14.0 mm away. The brain's eat signal outlasts a meal
by a few steps; when the meal ends the next sugar becomes the target, and the leftover signal
started a meal there with nothing under the mouth. So seed 994 found two sugars and 997 one;
foods found 3, not 5. The verdict (trials that ate) is unchanged. Every genuine meal in all food
tests had the mouth on that sugar in the step before; the loop now requires that
(docs/tracks/find-food-confirm2-PLAN.md, correction).
