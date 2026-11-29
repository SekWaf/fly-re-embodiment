# Step 1, second study: the published model with a real-fly turn rule (written before running, 2026-11-28 16:00)

Why: in runs/tunnel the published model on the body failed "more turns after the odor stops"
(PLAN.md there, Result). Cause found: the first hand-made rule from model turns to leg drive
(proportional) cancels the model's random left/right turns, weakens turning when the model
slows, drops errors beyond a quarter turn, and stays at drives where this body turns at only
40-100 deg/s. Real walking flies turn in body saccades: about 15 deg within 40-120 ms (median
90 ms), above 200 deg/s (Geurten et al. 2014, Front Behav Neurosci 8:365, read verbatim).
Body test (runs/tunnel/turn_sweep.json, 1.2 s holds from straight walking): outer/inner drive
0.8/0 turns 150 deg/s steady and 12 deg in the first 100 ms; 1.2/0 turns 234 deg/s and 18.5 deg;
1.5/-1.5 flips the body over.

Change (plume.WindNavigator translator = "saccade"; the first rule stays the default, so
earlier runs are unchanged): heading error kept up to a half turn; turning strength =
error / 15 deg (one real saccade), capped at 1; at full strength the drive pair is
outer 1.0 / inner 0 (between the measured 0.8 and 1.2 settings, chosen to give about 15 deg
per ~100 ms like a real saccade), blended linearly with the model's forward drive below that;
turning does not depend on forward speed. Chosen from the real-fly saccade and the body test
only; the scorecard was not used to choose it.

Same scene, measures, windows and rules as runs/tunnel/PLAN.md. New seeds: model and random
916-931 (16 each). No brain runs (the brain fly does not use this rule).

Judged once (scripts/tunnel_test.py --study saccade summary):
- Yardstick MET if, pooled over the 16 model trials: upwind velocity during > before, ground
  speed during > before, turn probability after > during, ground speed after < during; upwind
  velocity rises during odor in >= 12 of 16 trials; model upwind velocity during > random's;
  and random's upwind velocity rises in < 12 of 16 trials.
- If MET, this rule becomes the model walker's rule for later scorecards; the brain fly's
  runs/tunnel numbers are then scored against this yardstick.
Reported, not judged: body turning speed (0.2 s smoothed) per window and its 99th percentile,
the share of time the heading error exceeds 30 deg, and the picture.

## Result (judged once, 2026-11-28 17:58)

**Yardstick MET.** All seven rules hold (summary.json):

| Model, pooled over 16 trials | before | during odor | after odor |
|---|---|---|---|
| ground speed, mm/s | 7.85 | 9.20 | 8.09 |
| upwind velocity, mm/s | -0.87 | 6.64 | 1.48 |
| turn probability | 0.403 | 0.400 | 0.451 |

Upwind velocity rose in 16 of 16 model trials and 3 of 16 random-walker trials; model during
odor 6.64 vs random -3.51 mm/s. So this rule is now the model walker's rule, and the brain
fly's runs/tunnel numbers are scored against it: the brain fly still fails three of four
(slower in odor 5.22 -> 4.51 mm/s, fewer turns after 0.417 -> 0.325, faster after 4.51 -> 5.32);
its upwind shift (-1.28 -> 0.51 mm/s) is a quarter of this model's.

Reported, not judged (scratch calculation, 0.2 s smoothed body turning speed, deg/s):
saccade model before 87.5 / during 81.1 / after 131.3, 99th percentile 214; first rule
(runs/tunnel) 36.3 / 73.1 / 20.9, 99th percentile 117; brain fly 32.3 / 52.6 / 31.0,
99th percentile 83. Heading error over 30 deg: 34% of the time.

Caveat: the turn-probability rise after odor is small (0.40 -> 0.45, +13%) next to the model
without a body (0.13 -> 0.30). The body measure counts about 40% of frames as turns even in
clean air, in every walker and both rules (gait wobble), which flattens the contrast.
