# Whole food test, third full arm: search turns as pivots (written before running, 2026-11-29 09:35)

Why: runs/tunnel-cxpiv MET (the brain fly shows the whole real-fly wind-tunnel pattern with the
search stand-in's turns made as pivots). Earlier food arms: default 0 of 8, full 1 of 8 (first
search version), full2 0 of 8 (accumulate + measured smell). In every trial the fly passed food
0 in its first straight walk (about 1.2 s) and never came back.

Arm full3 (scripts/find_food_test.py): the full arm (measured steering mapping, compass model,
search stand-in, wind sense, the loop's 6-glomerulus smell input) with cx_model search_mode
"pivot", exactly as in runs/tunnel-cxpiv. No foot-on-sugar stop (not approved). Same scene and
the SAME seeds 990-997; the default arm already run on them is the paired control (not rerun).

Judged once (find_food_test.py summary, field met3): MET if full3 eats in >= 4 of 8 trials and
in more trials than the default arm (0 of 8).
Reported: foods found; first meal time; closest approach to food 0 before and after 3 s (does the
fly come back?); share of time in odor; steps with the mouth on food.

## Result (judged 2026-11-29 10:15): NOT MET

full3 ate in 1 of 8 (seed 993 at 1.26 s, the same trial and time as the first full arm: the
first 1.3 s are the same, before any search). Foods found 1. met3 = false.
Closest to food 0 before 3 s: 0.1-5.3 mm; after 3 s: 2.9-25.9 mm (only seed 995 came back,
to 2.9 mm). Share of time in odor 2-5%. Mouth on food only in seed 993. Path 348-400 mm.
Looked at after judging: the fly walks at about 12-13 mm/s without stopping (scene forward drive
1.0, hand-set); after odor loss the search stand-in slows it only to 0.85-0.9 of that, because
the odor encounters are short and weak and the published model's off response stays small
(0.13-0.18), unlike the 10 s odor pulse of the tunnel. Next pre-registered: PLAN-4 (real speed).
