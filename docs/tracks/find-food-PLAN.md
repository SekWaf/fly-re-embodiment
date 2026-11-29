# Whole test: does the brain fly find and eat food in the odor plume? (written before running, 2026-11-29 01:00)

Research doc step 8. Scene: configs/food_brain.toml (three sugar patches 8-21 mm away, odor
puffs carried by the wind, PuffPlume), 30 s, the loop brain of scripts/feed_closed_test.py
(sugar; eating decided by the brain). Seeds 990-997 per arm.
- default: the loop as it is (hand-made steering readout).
- full: plus the measured steering mapping (step 3), the separate compass model (owner
  decision 2026-11-28) and the owner-approved lost-smell search stand-in, wind sense on.
Hunger is not included (its own test is still running).

Judged once (scripts/find_food_test.py summary): MET if the full arm eats in >= 4 of 8 trials
and in more trials than the default arm.
Reported: foods found, time of first meal, a video of one full-arm trial (watch_fly --video,
offscreen).

## Result (judged once, 2026-11-29 04:05)
NOT MET. Full arm ate in 1 of 8 trials (seed 993, food 0 at 1.26 s, then headed for food 1 and
did not reach it); default arm 0 of 8. Rule needed >= 4 of 8 and more than default.
Exploratory, after judging: both arms walk about 12-13 mm/s and cover about 380-400 mm in 30 s;
the fly starts 12.5 mm from food 0 and comes within 0.1-10 mm of it (full arm: 0.1-5.3 mm),
then walks on and ends 20-240 mm away. It is inside the odor only 2-6 % of the time in the full
arm (2-38 % default). So the fly passes near the food but neither stays in the narrow plume nor
stops at the food. Note: the search stand-in in this arm was the first ("hold") version, whose
turns runs/tunnel-cxs showed never reach the body.
