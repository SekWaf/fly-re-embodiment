# Walking mode x wind, held still (PLAN)

Registered 2026-12-07 23:55 PT, before any scored trial (calibration runs on separate seeds are engineering).
Owner away ("You're on your own until tomorrow"). Decision D-FLY-5 is NOT answered: walking mode stays off in the
model default; this is an exploratory test to give the owner evidence. Wind gain 15 Hz per JO cell is one of the
owner-approved sweep values (D-FLY-4 option D, "Yes, sweep 5/15/40").
Runner: scripts/walkmode_run.py. Scorer: scripts/walkmode_score.py. Advisor input: Fable 5.2 high (2026-12-07 23:34).

## Question
With the turn cells (DNa02) lifted to their measured walking rate, does wind direction reach turning: does the
held-still brain's decoded turn follow the wind side, and with smell, turn into the wind?

## Factor and fixed settings
- Factor: walking mode off vs on. On = Poisson background onto both DNa02 cells (equal), 2 mV per event, rate X Hz.
  Off = same brain object, rate 0. Nothing else differs.
- X is calibrated before scoring on seeds 300-303 (air, no smell, no wind, 4 s): the rate that gives a DNa02 mean of
  both sides closest to 20 Hz (measured walking median 19.9 Hz, 5 cells, range 6-26; docs/tracks/dna02-measured-rates.md).
  Grid: 150, 300, 600, 1000 Hz on seeds 300-301; X = log-linear interpolation between the two grid rates that
  bracket 20 Hz (if none brackets, the closest grid rate), then checked on seeds 302-303 (mean 15-25 Hz) before
  scoring. Chosen X recorded in "Calibration" below before the scored run.
- Fixed: male map current defaults (runs/hungry-pilot/active-24001/manifest.json config), 24 h hunger, measured ORN
  with 8 Hz resting, measured DNa01+DNa02 decoder, wind encoder as in docs/tracks/wind-still-PLAN.md at 15 Hz.
- Arms per seed: walking mode off/on x smell 0 / 0.044 (both antennae) x wind off / from left / from right = 12.
  Front/rear omitted (no left/right claim depends on them). Mirrored control: wind left vs right.
- Seeds 129-136 (new development seeds; 121-128 used by the sweep; held-out 24100-24111 untouched). 4 s per trial,
  20 ms steps, no pre-history. n = 8 per arm, 96 trials. One repeat per worker must be identical.

## Measures
- Yaw = mean decoded turn request over 4 s, deg/s, + = left.
- Wind half-difference per seed H = (yaw[wind left] - yaw[wind right]) / 2. + = toward the wind (upwind turn).
- Input checks first (rule 4): (a) JO wind cells: active groups' spikes per cell in wind-left/right arms exceed
  wind-off, mean > SD across seeds, in both drive conditions; (b) walking mode on, smell 0, wind off: DNa02 left and
  right each 15-25 Hz (mean over seeds), and |L-R| < 5 Hz; (c) drive off arms: DNa02 below 5 Hz (as before).
  If (a) or (b) fails, the result is "not readable", not a fail.

## Pass rule (primary: smell 0.044, walking mode on)
1. Mean H > 0, greater than its seed SD, and H > 0 in at least 7 of 8 seeds, and mean H >= 20 deg/s. Basis for
   20 deg/s: about three times the seed-to-seed SD of yaw in the held-still wind sweep (3-7 deg/s), and a turn rate
   that would bring a fly 90 deg into the wind within about 5 s.
2. Improvement over walking mode off: paired (H_on - H_off) mean greater than its SD.
Both needed. Reported separately, descriptive: smell 0 with walking mode on (real flies drift downwind without
smell, upwind with it; Alvarez-Salvado et al. 2018, not re-checked), and the wind-off lean (yaw on minus off).

If input check (b) fails on the scoring seeds although calibration passed, any recalibration and rerun is
labelled a deviation and reported with the first result.
Also reported: total JO spikes per group in wind-left and wind-right arms (the brain is not mirror-symmetric: JO
C 46/22, E 157/110 cells), and the wind lean ((left+right)/2 - off) per condition. Note: the same seed in off and
on arms diverges from the first step (the drive draws random numbers), so pairing is nominal and the paired SD is
conservative. Trials start from rest (no pre-history); calibration shares this.

## What counts against
- Mean H < 0 beyond its SD with >= 7/8 seeds negative: the brain turns DOWNWIND (the wind trace,
  docs/tracks/lateral-signal-trace.md, predicts this from DNae005/DNa03 being stronger on the downwind side).
  Reported as "wind reaches turning, but away from the wind".
- H within noise with walking mode on (|mean| <= SD; scored as "FAIL: wind side within noise"): lifting the turn
  cells is not enough for wind to steer, or the decoder turns too little (cannot be separated).
- A large same-direction shift in both wind arms (a lean) without a left/right difference.

## Cannot show
Walking, source finding, or eating; that the walking-mode input is the real cause of walking-state firing (its
source is unidentified); behaviour at other wind gains or rates; front/rear behaviour; anything about the owner's
decision, which stays theirs.

## Plan review (2026-12-07 23:52 PT, independent agent, before any scored trial)
Verdict OK to run after two fixes, both applied before scoring: setup checks copied from wind_still_run into
walkmode_run.build and JO sizes checked by the scorer; plan gaps filled (basis for 20 deg/s, calibration grid and
rule, date, deviation rule). Also applied: scorer reports "within noise", wind-arm lean, total JO spikes, check (c) at
both smell levels, zero H counted as neither sign. Not changed: the repeat check covers the "on" arm only.

## Calibration
Seeds 300-301, 4 s, air: DNa02 mean of both sides 15.0 Hz at 150, 36.3 at 300, 59.4 at 600, 78.8 at 1000 Hz
(DNa01 stays 0-1.25 Hz; air yaw -15 to +6 deg/s). Bracket 150-300: X = 150 x 2^((20-15.0)/(36.3-15.0)) = 177 Hz.
Check on seeds 302-303: DNa02 L/R 21.5/20.0 and 18.5/19.75 Hz (mean 19.9), in range. Scored run uses X = 177 Hz.

## Result (2026-12-08 00:58 PT; independent review 01:00: result stands, re-score byte-identical, wording corrected)
Deviation (before any score was seen): the scorer crashed on a bug of mine ("JO total" entries were read as input
checks); fixed the filter to the per-cell "JO " checks only, no rule changed, then scored. runs/walkmode/score.json.
Inputs pass: wind cells driven on the intended side; walking mode on puts DNa02 at 17.9/19.5 Hz (no smell) and
18.1/16.6 Hz (smell); off arms 0.1-1.5 Hz. Repeats identical. Verdict: FAIL by the registered rule.

Wind half-difference H (+ = turn toward the wind), deg/s, mean (SD), seeds with H > 0, n = 8:
| walking mode | smell 0 | smell 0.044 |
|---|---|---|
| off | +1.00 (1.86), 6/8 | +1.94 (3.74), 5/8 |
| on | +8.50 (5.15), 8/8 | +7.21 (5.68), 7/8 |
- Criterion 1 (smell 0.044, on): mean > SD and 7/8 seeds met, but 7.2 is below the 20 deg/s bar -> not met.
- Criterion 2: improvement on - off at 0.044 +5.27 (SD 7.14) -> not met.
- Not "downwind" and not "within noise". Reviewed wording: with walking mode on, the decoded turn is about 7-8
  deg/s more leftward in left wind than in right wind, mostly from the left-wind arm (no smell: yaw -6.2 wind off,
  +10.5 left wind, -6.5 right wind). Direction toward the wind is not established by a mirrored test (the brain is
  not mirror-symmetric; JO C 46/22, E 157/110). Smell makes no clear difference (8.5 vs 7.2).
- H comes from DNa02 (wind half-difference of DNa02 L-R 2.2 Hz no smell, 1.7 smell, x gain 4 deg/s per Hz); DNa01
  stays ~0. Walking mode acts as a gain: wind-driven DNa02 L-R 0.2-0.5 Hz off vs ~2 Hz on.
- DNae005, DNa03, PS059 still lean downwind (half-differences -3, -4, -10 Hz) but respond mainly in the right-wind
  arm; their downwind push does not reach the decoded turn.
- Lean (wind off, on minus off, no smell) -6.5 (SD 11.5); wind-arm leans within their SDs but as large as H
  (on/0 +8.2, SD 14.4).
- Cannot show (review): symmetric steering toward wind; anything in closed loop, walking or eating; other gains or
  rates; that the walking drive is the real cause; held-out seeds not used (exploratory).
- JO totals per wind side: left wind C_left 1,961 + E_right 4,677; right wind C_right 946 + E_left 6,676.

### Addendum 2026-12-08 01:25 PT (advisor 2 via the owner's API; saved-count trace; observation, not a test)
- Better wording: wind BRAKES both turn cells; the side difference is a residue of an uneven brake. DNa02 L/R Hz,
  walking mode on, no smell: wind off 17.9/19.5, left wind 15.3/12.7, right wind 3.7/5.5 (smell: 18.1/16.6,
  15.0/12.0, 2.7/3.2). Right wind returns the cells to the floor; input check (b) covered wind-off arms only.
- What brakes them (scripts/walkmode_input_trace.py, walkmode_upstream.py; weight x sender spikes, ranks only):
  right wind -> GNG316 (both sides; inputs DNge027, DNg22) -> DNpe023 -> MDN (backward-walking command cells; per
  cell ~42 Hz in right wind vs ~6 Hz left, ~0.3 Hz off; same with walking mode off) -> inhibitory GNG562, LAL046,
  PS059, GNG515, LAL120_a, CB0677 onto both DNa02. Net inhibitory input to DNa02 in right wind ~18x wind off.
- Next: docs/tracks/walkmode-gain-PLAN.md (gain 5/15/40 x left/right/front; count-matched arm).
