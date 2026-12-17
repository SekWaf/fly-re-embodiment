# Where do smell and wind stop working together? (written 2026-12-16 19:40, before any run)

Owner 2026-12-16 19:18: "Yes, trace it".

## Question
A fly in wind turns upwind when vinegar arrives. Our brains do not. Follow smell, the wind's side, and smell x wind through the brain, stage by stage, and compare each stage with published recordings. The first stage that does not match is where to look for the repair.

## Run (sw_trace.py)
Frozen Q31-34 (main) and repaired lo_31-34 (second look). Held still, walking legs, heading peak in, 8 headings x wind +-45, +-90, +-120 deg or none (mirrored). 2 s clean wind, then from the very same state: clean wind goes on, or vinegar 0.135 on both antennae. All brain cells kept for 0-340, 340-1000 and 1000-2000 ms.
Per cell type (Hz): S = smell effect, both sides averaged. W = wind-side effect = ((left - right) with wind left - the same with wind right) / 2, clean. X = the same in smell minus W: the smell x wind-side signal. For fan-shaped-body columns also the peak height across headings, smell against clean.

## Recorded stages, and what counts as a match (fixed now)
Brightness recordings give a direction only; 1 Hz is an ASSUMED smallest visible answer. Window 340-1000 ms. A stage matches if >= 3 of 4 frozen brains match.
| # | stage | recorded | match |
|---|---|---|---|
| 1 | PFNa, PFNm+p (wind) | strong wind side; little change in smell (Currier 2020) | |W| >= 1 and |X| < half |W| |
| 2 | AD1b2 (lateral horn) | vinegar up, no wind direction (Matheson 2022 Fig. 2) | S >= 1 and |X| < half S |
| 3 | MBON12; MBON13+14; MBON15-19 | vinegar up, no wind direction (same) | S >= 1 and |X| < half S, each group |
| 4 | FB5AB | vinegar up, no wind direction (Fig. 4) | S >= 1 and |X| < half S |
| 5 | FB5V | pushed down in smelly wind (Lanz 2026 Fig. 6) | S <= -1 |
| 6 | hDeltaK; PFG | peak height smell / clean 1.40 and 1.38 in walking flies | both ratios 1.1 to 1.7 |
| 7 | hDeltaC+K | peak height smell / clean 1.44 (Kathman 2026, no-smell included) | 1.1 to 1.8 |
| 8 | turn cells | toward the wind (behaviour) | X turn order >= 8 deg/s |
Rows 6 and 7 were used in fitting, so a match there is not evidence. FC2, PFL3 and the side-tuned lower cells have no smell x wind-side recording that I know of; a separate literature search is running (lit/trace/).

## Then
- The first failing recorded stage is the candidate. Before it is called a cause: force only that stage to its recorded behaviour, in the same replay, with the mirrored wind and a same-size push on matched other cells as controls. Cause supported if the turn passes the standing rule (>= 8 deg/s, 95% interval over 4 brains above 0, above control).
- If all recorded stages match and the turn still fails, the loss is at an unrecorded stage. Then list, as an observation, which cell types carry X and which inputs of the turn cells carry or cancel it.
- Counts against the idea "smell x wind is not joined": X already >= 2 Hz in several types that feed the turn cells.

Cannot show: hunger is absent; held still, so nothing that needs turning feedback; brightness is not firing rate; wind encoder shape between measured angles is hand-set; n = 4 fits of one animal's map.

## Result, stage by stage (2026-12-16 20:40; frozen Q31-34, window 340-1000 ms)
| # | stage | match | what we got (4 brains) |
|---|---|---|---|
| 1 | PFNa wind | 4/4 | side 7.1-8.9 Hz, hardly changed by smell |
| 1 | PFNm+p wind | NO 2/4 | side 9.1-11.8 Hz, but smell removes 3.2-8.7 of it and lowers them 7-12 Hz (recorded: little change) |
| 2 | AD1b2 smell | NO 1/4 | +0.8, 0.2, 3.2, 0.2 Hz |
| 3 | MBON12 smell | NO 0/4 | 0 Hz, silent throughout |
| 3 | MBON13+14 smell | 3/4 | +1.4, 3.5, 0.1, 2.2 Hz (group mean; MBON13 itself is silent) |
| 3 | MBON15-19 smell | NO 0/4 | 0 Hz |
| 4 | FB5AB smell | 3/4 | +32, 0.4, 1.3, 17.7 Hz |
| 5 | FB5V pushed down | NO 0/4 | no change |
| 6, 7 | hDeltaK, PFG, hDeltaC+K peak | 4/4, 4/4, 3/4 | (fitted, not evidence) |
| 8 | turn | NO 0/4 | +1.7, 0.1, -4.4, 2.8 deg/s |
Repaired lo_31-34: the same stages 2, 3 and 5 fail; PFNm+p then match 4/4.
First failing smell stage: the outputs of the memory centre (MBONs) and AD1b2. Both are upstream of FB5AB and the goal circuit.

**Measured firing for six MBON types exists and was never a target** (Huang 2024 Nature, voltage imaging in behaving females, source data read by me, mb_numbers.py; spontaneous n = 20, apple cider vinegar n = 12):
| type | recorded at rest, Hz | recorded change in vinegar | ours at rest | ours in vinegar |
|---|---|---|---|---|
| MBON11 (g1pedc) | 37.2 | +23.6 | 5-8 | +0.9 to 6.9 |
| MBON12 (g2a'1) | 21.5 | +8.1 | 0-0.2 | 0 |
| MBON13 (a'2) | 16.5 | +11.5 | 0-0.6 | 0-0.1 |
| MBON14 (a3) | 15.5 | +13.4 | 1.2-3.4 | +0.1 to 5.2 |
| MBON17 (a'3m) | 13.4 | +12.2 | 0-2.8 | -0.8 to 0 |
| MBON18 (a2sc) | 10.9 | +5.0 | 0.9-2.5 | -0.1 to 1.3 |
Compartment-to-number names from memory of Aso 2014 / Li 2020 (UNVERIFIED for MBON17 = a'3m). An older electrical recording we did fit gives lower rest rates for MBON11 (5.8) and MBON18 (1.8, Vrontou 2021), so method or state matters.

## Cause test, written before running it (mb_test.py)
Same replay. The cells are held at the recorded firing from the start (rest), and in vinegar at rest + recorded vinegar change; nothing else is altered. Both sides equal, so no direction is put in.
Arms: as fitted; MBON six held at recorded values; the same rates on the same number of random never-recorded central cells (control); AD1b2 +18.7 Hz in vinegar only (size is Frechter's for E2-hexenal, NOT vinegar: labelled assumption); MBON six and AD1b2 together.
Measure: X = turn toward the wind in vinegar minus in clean wind, same arm. Main window 340-1000 ms, as in the table; first 340 ms also reported.
Cause supported: X >= 8 deg/s, 95% interval over 4 brains above 0, above the random arm. Otherwise these silent stages are real mismatches worth repairing but not the (only) cause.

## Cause test result (21:40): NOT supported
X, 340-1000 ms, mean of Q31-34 and 95% t interval, deg/s (mb_stats.py): as fitted 0.07 (-4.95 to 5.08); MBON six at recorded rates 0.11 (-5.15 to 5.38); random cells 0.27 (-4.60 to 5.14); AD1b2 0.23 (-5.00 to 5.45); MBON six + AD1b2 0.19 (-5.25 to 5.64). No arm above random cells, in any window. The held cells did fire as recorded (19.0 at rest, 30.9 Hz in vinegar, mean of the six).
So the silent memory-centre outputs are a real mismatch, but not the (only) cause of the missing turn.

## Where the signal goes after the recorded stages (OBSERVATION, not a test; sw_phase.py, sw_pfl3.py, sw_goal_parts.py)
- The wind's direction is at least partly held in compass terms by hDeltaC, FC1, FC2, FC3 in the frozen brains, and vinegar makes most of them stronger. So smell and wind DO meet, there.
- PFL3 is the largest single direct source of X for DNa02 (not the only one: in Q33 it is -0.49 of -1.05), with a different sign per brain (Q31 toward, Q32 about 0, Q33 away, Q34 toward).
- The goal input of PFL3 disagrees with itself. How well each part lines up with the heading input (PFL3 left minus right, wind left minus right, +-45 and +-90 deg only; negative would favour the upwind side because PFL3 crosses to the other DNa02; the turn score itself is POSITIVE upwind; this is an alignment, not a measured turn), vinegar, Q31-34: FC2A -40.3, -36.9, +15.9, 0.0; FC2B under 1 Hz, then +17.2, +8.6, +9.5; hDeltaH under 1 Hz, then +15.4, +6.7, +9.1.
- Fits with the 12-15 note in confirm-cause-PLAN.md: no recording fixes where the goal cells point.

## Second cause test, written 21:55 before running it (gp_test.py)
Question: do FC2B and hDeltaH cancel the upwind turn? Same replay, Q31-34. Arms, cells held at 0 Hz from the start, both sides: FC2B + hDeltaH; FC2A; the same number (36) of random FC3 cells (control). "As fitted" is taken from mb_test.json (same code, seeds and replay).
Measure and rule as above: X >= 8 deg/s, 95% interval over 4 brains above 0, above the control arm, for FC2B + hDeltaH. Expected if the idea is right: that arm goes toward the wind and the FC2A arm away.
Known limit of the rule: with the goal set by hand these brains turned only 2.6-8.0 deg/s (confirm-cause-PLAN.md, 15:24), so a right idea could still miss 8. The rule stays; a same-sign rise in 4 of 4 brains below 8 is reported as an observation.
Counts against: FC2B + hDeltaH silenced gives no more upwind turn than the control. Silencing also lowers PFL3's total drive; PFL3 rates are reported.

## Second cause test result (22:59): NOT supported
X, 340-1000 ms, deg/s, Q31-34, mean and 95% t interval (out/gp_test.json; as fitted from out/mb_test.json):
| arm | brains 31, 32, 33, 34 | mean (95%) | minus FC3 control |
|---|---|---|---|
| as fitted | 1.67, 0.13, -4.36, 2.82 | 0.07 (-4.95 to 5.08) | |
| FC2B + hDeltaH off | 1.52, 2.06, -5.37, 2.48 | 0.17 (-5.74 to 6.08) | 0.27 (-1.93 to 2.47) |
| FC2A off | 0.44, -2.10, -0.98, -2.51 | -1.29 (-3.39 to 0.82) | -1.19 (-6.01 to 3.63) |
| FC3 off (control) | 1.75, 0.25, -3.99, 1.60 | -0.10 (-4.36 to 4.17) | |
The disagreement between goal parts is there, but removing one side does not give a smell-caused turn. Held cells were at 0 Hz. PFL3 fired 5-18 Hz in vinegar in that arm, control 8-18.
Observation: without FC2B + hDeltaH the TOTAL turn toward the wind rises with or without vinegar (clean 3.85, -1.70 to 9.40; control -0.12). That is a wind effect, not a smell effect, and its interval crosses 0.

## All descending cells (OBSERVATION; sw_dn.py, out/sw_dn.txt)
Of 472 descending types with cells on both sides, 19 carry the wind's side in clean wind (same sign, >= 1 Hz in all four brains), and none carries smell x wind-side that way (frozen and repaired). Four types (frozen) and one (repaired) pass 1 Hz in a single brain. So no descending type left out of the turn score carries it consistently at that size. Signals spread over many types, in one-sided types, or short-lived ones could be missed.

## What this trace says, taken together
1. First failing smell stage against recordings: AD1b2 and the memory-centre outputs (silent or low). Real mismatch; holding six of them at recorded rates does not bring the turn.
2. Smell and wind meet in the goal circuit (hDeltaC, FC1, FC2, FC3), but what reaches the turn cells, mostly through PFL3, has a sign that differs between brains.
3. Two recordings argue that this is not where a real fly starts the turn. Siliciano 2026, 6 flies: a goal fixed at upwind (slope 1) lies outside both intervals (-0.99 to 0.61 and -0.43 to 0.33; left-out-connections-PLAN.md, result A, narrow strip, tethered). Whether FC2 simply follows the current heading is undecided by our own rule. Matheson 2022 Fig. 6H (helper's reading, not re-read by me): silencing hDeltaC/K left upwind orientation in the first 5 s intact (the first turn itself was not measured). So setting FC2 to point upwind would not be a measured repair.
4. Where a real fly joins smell with the wind's side before the first turn has no recording that we found (lit/trace/answer.md). The cause of the missing turn is therefore still NOT established.
Not shown: combinations with hunger, dopamine or a moving body; AD1b2 size was borrowed from another odor; MBON17 = a'3m is from memory (UNVERIFIED); n = 4 fits of one map.

## Independent check (Codex Astra 6.2, 23:10): PASS WITH CORRECTIONS, all worked in above
Every number reproduced; holds, state copies and silenced cells verified in the code. Limits it added:
- The holds failed to rescue the MEAN turn. A part in the cause remains possible, and averaging can hide answers at single headings (Q34 reaches +17 deg/s at one heading with both holds).
- Constant holds remove the natural timing. The two test scripts did not save the sense-cell readback; the same inputs were confirmed in the companion run (tw_on_Q.log).
- The random control cells match in number, not in left/right balance (7/9 and 22/14), and "never recorded" was judged only by a blank class label.
- Stage table: MBON12 and MBON13 are low, not strictly silent; in the repaired brains FB5AB and hDeltaK also fail.

## Next look, written 23:25 before running it (OBSERVATION only: which route do the taught brains use?)
The older brains ja31-34 were TAUGHT to turn upwind in smell (astra63 round 3) and did so at the held-still gate, at the cost of some recordings. So this model class can make the turn. Teaching is not an allowed repair. Their route is used only to name cell types whose recordings should be looked up.
Run: sw_trace.py unchanged on ja31-34. Read: turn X (does the turn appear in this replay? if X < 8 in a brain, its route is not read); then types with smell x wind-side >= 2 Hz and the same sign in all turning brains, and the largest direct inputs of DNa02 and DNa01. Nothing found here may be copied into a brain unless a real-fly recording supports it.
Result (23:51, OBSERVATION; out/sw_read_t.txt): turn X 33.6, 3.8, 50.6, 46.9 deg/s in ja31-34; three brains turn, 32 is not read. Their goal circuit is nearly silent (hDeltaK 1-2 Hz peak, PFL3 gets no X), so they do not use it. Signal at least 2 Hz with the same sign in all three: SAD005, SAD006, SAD007, SAD008, DNge123, CB0244, GNG494, LAL018, DNa11, DNa15, DNa16, PS018_a and others. Largest direct X inputs: DNa01 from DNge123 and SAD008; DNa02 from AN03A008, SAD005, SAD007, SAD008, PS018_a or DNa11, differing per brain.
Reading: a route outside the goal circuit can carry the turn in this wiring. It is an invention of the teaching: many of these cells reach 20-120 Hz side differences, these brains miss many recordings (trace stages 1, 3-7), and they are from an older recipe, so this is no like-for-like comparison with Q31-34. Cause of the real turn: still not established.

## Recordings of the taught route (2026-12-17 00:11; helper search, lit/taught/answer.md, links not re-read by me)
Wind-direction or smell recordings: NOT FOUND for any of the 16 types. DNa11, DNa15 and DNp15 have turning data only (walking, flight and visual course correction). LNa wind answers did not change significantly with 10% vinegar (Currier 2020). No published experiment found that follows a smell-gated wind signal from the antennae to the steering cells outside the goal circuit.
So: no measured value is available to repair the step where smell and the wind's side join. The taught route is not copied. DNa11's one-sided push (over 200 deg/s, 2026 preprint) could check the turning end, but not this step.
This look at the taught brains and the search were not independently checked.
