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
