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
