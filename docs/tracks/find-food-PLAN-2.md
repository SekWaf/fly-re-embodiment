# Whole food test, second full arm (written before running, 2026-11-29 05:45)

Why: runs/find-food (NOT MET, full arm 1 of 8, default 0 of 8). The full arm's search stand-in
was the first version, whose turns never reach the body (runs/tunnel-cxs), and its smell input
was the loop's 6-glomerulus input, which lacks the real near-side DNa02 rise for odor on one
antenna (runs/fictive-odor; the measured input has it, PLAN-measured.md MET 4/4). In the full arm
the fly heads for food 0, misses it by 0.1-5 mm and walks on without turning back.

Arm full2 (scripts/find_food_test.py): the full arm with (a) the search stand-in's turns adding
up to one target heading as in the published model (cx_model search_mode accumulate) and (b) the
measured smell input of step 4 (scripts/odor_dn_trace.py MEASURED). Nothing else changed.
Same scene and the SAME seeds 990-997, so the default arm already run on them is the paired
control (not rerun). Written before runs/tunnel-cxa and runs/tunnel-cxm are judged.

Judged once (find_food_test.py summary, field met2): MET if full2 eats in >= 4 of 8 trials and in
more trials than the default arm (0 of 8).
Reported: foods found, first meal time, closest approach to food 0, and a video of one trial.

## Result (judged 2026-11-29 07:55): NOT MET

full2 ate in 0 of 8 trials (default 0 of 8, first full arm 1 of 8). met2 = false.

| seed | closest to food 0 (mm), full2 | at (s) | full | default |
|---|---|---|---|---|
| 990 | 3.4 | 1.36 | 1.1 | 3.7 |
| 991 | 4.3 | 1.02 | 4.5 | 9.9 |
| 992 | 0.2 | 1.18 | 2.6 | 6.4 |
| 993 | 3.9 | 1.24 | 0.1 (ate) | 2.9 |
| 994 | 4.7 | 1.26 | 5.3 | 7.3 |
| 995 | 3.3 | 1.22 | 5.0 | 8.5 |
| 996 | 6.6 | 1.44 | 3.9 | 2.3 |
| 997 | 7.3 | 0.82 | 1.1 | 2.2 |

Foods found 0. Path 386-400 mm in 30 s (about 13 mm/s, no stops); the fly is in odor
(max antenna odor > 0.05) in only 1-7% of steps. In every trial of every arm the closest
approach is the first straight walk (about 1.2 s); no trial comes back to food 0.

What the trials show (not judged): in seed 992 the labellum was on the sugar for 0.14 s
(7 steps) while the fly walked across at full drive; the proboscis motor neurons fired 0 spikes
and it walked on. In full 993, the one meal, the labellum was on the sugar 0.10 s before the
first proboscis spikes and the fly ate. So reaching the food is not the limit; the fly crosses
the food without stopping, and the brain's eat decision needs about as long as the crossing
takes. A real fly stops when its legs touch sugar (leg taste neurons; their circuits are in the
nerve cord, absent from the brain data; the reference is to be checked), and it searches locally
after losing the odor or after a meal. The search stand-in here (accumulate) does not keep the
fly near the plume (runs/tunnel-cxa NOT MET: the slowed body cannot turn).
