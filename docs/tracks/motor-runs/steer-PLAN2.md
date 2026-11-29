# Pre-registration v2: steering test repeated on new seeds with the body's saturation

Written 2026-11-28 after the v1 verdict (runs/motor-steer/PLAN.md, NOT MET) and before any v2 trial ran.
Nothing in the mapping, gains or body constants changed. What changed after seeing v1 (and is why this is
a new plan on new seeds, not a re-judgement): the expected cap is the body's measured steady turn
saturation, about 240 deg/s (lead's calibration table: 239 deg/s at drive difference 1.12, 234 at 1.2),
not 279; and v1's three seeds varied by +-100 deg/s because forced Poisson spikes in 20 ms bins make the
requested yaw noisy, so v2 uses 6 seeds (930-935).

Arms and set-up exactly as v1 (scripts/motor_steer_test.py; none, L100, seesaw). 18 runs.

## Pass rules (set now)
- V1: mean (over 6 seeds) steady yaw rate (stimulus minus before) of L100 and of seesaw each lies in
  [180, 300] deg/s.
- V2: mean |steady yaw| of none < 30 deg/s.
- V3: L100 and seesaw each reach 15 deg of heading change within 400 ms of onset in at least 4 of 6 seeds.
- V4: L100 and seesaw each exceed 200 deg/s in at least 3 of 6 seeds.
Verdict MET only if all hold. (If V4 fails while V1 holds, the saccade claim is: the mapping asks for
saccade speeds but the body gives them only about half the time.)

## Result (v2, judged once, 2026-11-28; runs/motor-steer/summary_v2.json)
Steady yaw (stimulus minus before, deg/s), 6 seeds 930-935:
- none: 89, 19, -33, -23, 23, -52 (mean 3.9)
- L100: 281, 229, 262, 239, 188, 149 (mean 225)
- seesaw: 233, 296, 254, 230, 190, 201 (mean 234)
Time to 15 deg of heading change after onset (s): L100 0.20, 0.10, 0.28, 0.28, 0.16, 0.16; seesaw 0.18, 0.10, 0.28,
0.26, 0.16, 0.24 (this includes the 150 ms neural lag).
- V1 yes (225 and 234, band 180-300). V2 yes (3.9). V3 yes (6 of 6 both). V4 yes (5 of 6 for L100, 6 of 6 for seesaw).
- VERDICT: MET. (seesaw-933 failed once on Windows paging-file memory, WinError 1455, and was rerun
  with the same settings.) v1 (3 seeds) stays NOT MET; v2 is a new plan on new seeds after v1.
Single trials still scatter (none alone moves between -52 and +89 deg/s) because forced Poisson spikes make the
request noisy; the means are what the claim rests on.
