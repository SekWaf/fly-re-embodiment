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
