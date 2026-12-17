# Is wrong firing inside the brain the reason the fly misses the food? Confirmation PLAN
Written 2026-12-14, owner's request 11:54 ("create a plan properly to confirm if this speculation is correct"). Checked once by a fresh agent (Codex Astra 6.2); its eight findings are worked in below.
Written before the held-out test of the navigation fit (nav-fit-PLAN.md) was read and before any run below. Seen already: all results in signal-audit-PLAN.md and staged-fit-PLAN.md, and the recording gates of N31 (pass),
N33 (fail: PFNa 23.6, needs 25) and N34 (fail: PFNa 23.3, 88 unsettled cells).

## The claim, and what would make it false
Claim W: the simulated fly does not find food by smell because some of its brain cells fire differently from a real fly's.
A list of wrong cells does not show that. W counts as confirmed only if all of these hold:
1. Body, arena and senses do not prevent it (step 1).
2. The cells fire outside the real cells' range (step 2).
3. Changing ONLY their firing, with every connection strength left alone, brings the turn toward food smell; taking it away removes it (steps 3, 4).
4. Recorded firing does it and scrambled firing does not (steps 3, 4, 5).
5. The fly then finds food behind it, over fresh brains, significantly (step 5), and the owner sees it go there.
Rivals: real flies would not go either (P2); the wiring map or the kind of model cannot do it (P3); the fault is in cells nobody has recorded (P4); body, arena or inputs (P5); connection strengths rather than firing (P6).

Unit everywhere: one brain (an independent fit). Walks, headings and mirror images are repeated measurements of it. Test: one-sided exact sign-flip over brains; under "the label makes no difference" the two arms can be
exchanged, so the test is exact. Every result also gives n, mean, SD between brains and a 95% interval, and the mean must exceed the SD (AGENTS.md rule 7).
Before any output is read: check per side that smell and wind reach the intended sensory cells, also in the arms where they should be absent.

## Step 1. Body and arena, no brain
Passed already: inputs exact in 96/96 walks; every ordered turn goes the right way. Known fault: orders of 20 deg/s or less come out at 55-60%.
- 1a. Fix that calibration. Pass: ordered 10-80 deg/s come out within 25%, 4 bodies, both directions.
- 1b. Positive control: the published walking model fitted to real flies gives the orders to OUR legs in OUR arena. Same starts as step 5, smell / food undetectable, 4 bodies, 48 walks per arm from behind, 60 s.
  Pass: smell minus undetectable >= 20 points from behind (the model as a bare point: 36% against 5%). Fail: fix P5 first; nothing about the brain follows.
1b gives the real-fly mark for step 5. It is a model of real flies, so it bears on P2 but cannot settle it.

## Step 2. Scorecard
One frozen table: every published number found for the route, with the real spread and units as measured (spikes, voltage and brightness are not mixed; a brightness ratio is never turned into a firing rate). Each row is marked "used in a fit" or
"never used". Match = within mean +- 2 SD; if only read off a figure, within a factor of 2. Scored in the original brains 31-38, and the repaired ones. Memory (Kenyon) cells are scored on how hard they fire, not only how many.
This says which cells are wrong. It says nothing about cause.

## Step 3. The direct test: change only the firing, in the original brains (held still)
Brains: the eight original ones, 31-38, already fitted; none of their settings changes. Force the corrected firing (per cell, average of the repaired development brains that pass every recording gate) into:
(a) the first smell relay, (b) the recorded wind cells, (c) the navigation centre, (d) all of them.
Controls: each brain's own firing forced back in (must change nothing: < 2 deg/s); the mirrored pattern (turn must swap sides); the same rates shuffled among the same cells.
Measure per brain, used in steps 3 and 4: smell-caused turn toward the wind = turn with vinegar minus turn in clean air, wind from 45 and 90 deg, averaged. Left wind and right wind must each turn the fly the correct way on their own; a one-sided answer scores as a fail.
Pass: (d) mean >= 8 deg/s smell-caused; (d) above own-firing and above shuffled, p < 0.05 each; at least 6 of 8 brains swap sides with the mirror.
(a)-(c) show which correction matters (exploratory, no verdict).
Pass = firing alone is enough to bring the turn back. Fail = firing alone is not enough in these brains; then compare with step 4, where strengths are refitted too (P6).
Weak point, stated now: how real steering cells answer smell and wind together is not recorded; that part of the forced pattern is the repaired model's own prediction.

## Step 4. The repair on fresh brains (held still)
Recipe: both repairs plus the corrections step 2 calls for (known: PFNa too low, memory cells at the ceiling, brains that do not settle within 3 s). Tuned on brains 31-34 only and on recordings only, never on a turn or a walk. The number of versions
tried is reported. Frozen only when 4 of 4 development brains pass every recording gate. Then new random starts 41-48: all are run, none replaced, all stay in the count.
Three versions of each, same start and wiring: repaired; unrepaired (navigation step left out); scrambled (same fit, same numbers attached to the wrong conditions: smell and clean exchanged, wind sides exchanged).
Firing swap inside each brain, strengths fixed: repaired firing into the unrepaired brain, and the reverse.
Pass, all four: at least 6 of 8 repaired brains pass all recording gates AND, the same brains, turn >= 12 deg/s with smell with >= 8 of it caused by smell; repaired above unrepaired, p < 0.05; repaired above scrambled, p < 0.05;
each firing swap moves the turn at least half way (restores it / removes it), p < 0.05.

## Step 5. The owner's test: food in front vs behind (walking, the same eight fresh brains)
A fixed trial table, written before: 12 draws of body, plume and wind; each draw used once with food ahead, behind, left and right (15 deg off the axis, alternating sides). So a front/behind pair differs only in the starting heading.
Arms: food can be smelled; food is there but undetectable until touched. 60 s; found = foot or mouth on the sugar. Heading is held by the separate compass model approved by the owner on 2026-11-28.
First, behind: 8 brains x 3 versions x 2 arms x 12 = 576 walks. Smell advantage = found with smell minus found without. Pass, all three, p < 0.05 each:
A. repaired: advantage > 0. B. advantage in repaired above unrepaired. C. advantage in repaired above scrambled.
Then, only if that passes: ahead, left and right for the repaired fly, another 576 walks, for the front/behind comparison and to show it is not a one-side habit.
Chance that all three pass, simulated beforehand (advantage spread 10-15 points between brains): 86-94% if our fly is as good as the real-fly model (+31 points), only 22-30% if half as good (+15). So:
- whole 95% interval below +15 points, with the recordings matched: counts against W;
- anything between: inconclusive, and said so. No walks are added after looking.
The behind walks are run even if step 4 misses its turn limit, because the claim is about finding food, not about 12 deg/s; then only the repaired fly, both arms.
The owner's eyes: median pairs chosen by a rule fixed beforehand, smell and no smell unlabelled; the owner says which fly goes to the food, and the answer is recorded.

### Added random turns (owner's decision)
Real flies make random turns. Our brain makes none. Without them the real-fly model finds food behind it in 0 of 1,000 tries (36% with them). In that model the turns also depend on smell, so this does not prove our fly needs them.
The test above is run first WITHOUT them. If it fails from behind with the turn working in step 4, and the owner agrees, it is repeated with the measured random turns (30 +- 10 deg every 0.75 +- 0.17 s; Demir 2020), same draws in every arm, blind to
smell, wind and food. Both results are reported; then every p limit in step 5 is 0.025 instead of 0.05 for both runs, and a pass that needs the turns is called "finds food with added random turns".

## If the repaired brains match the recordings but do not turn
Teach copies of brains 31-34 to turn while every recorded cell stays on its recording. If that works in >= 3 of 4: map and model can do both, so recorded firing alone does not settle the answer; it does not say which cells are at fault.
If it does not work from two sets of starts: P3 is favoured, not proven.

## What each outcome lets us say
| Result | Conclusion |
|---|---|
| 1, 2, 3, 4, 5 pass | W confirmed for this model |
| 4 and 5 pass, 3 and the firing swaps fail | The repair works, but through connection strengths, not firing: W as stated is wrong (P6) |
| 4 passes, 5 does not | Wrong firing explains the missing turn, not the missing finding |
| Recordings matched, 4 and 5 fail | W not supported; branch above |
| Recordings not matched in >= 6 of 8 | No verdict: the correction was never delivered |
| Scrambled does as well as repaired | Recorded firing is not what does it |
| 1b fails | Body or arena; nothing about the brain follows |

## Cannot show
Eight fits of one wiring map are eight solutions of one model, not eight flies. Recordings are mostly from females; the map is male. The real-fly mark is a model, not flies in our arena. The compass is a stand-in. Cells without recordings stay unknown.

## Order, time, rules
1 -> 2 -> 3 -> recipe -> 4 -> 5. Today's run on N31-34 finishes first and is development only; it may not change any rule here.
Estimated from measured speeds (half the computer, heat guard): steps 1-3 about 1-2 days; recipe about 1 day; fits of 8 brains about 30 h; behind walks about 48 h; the other starts another 48 h. About 6-9 days if nothing stops it; step 3 gives the first real answer in 1-2 days.
Changes after seeing results are labelled deviations. One independent check of the finished result at the end.

## Run log
2026-12-14 14:18 owner: "Yes, start". Scripts written before their runs: s1_table.py (body table, bodies 511-514), legs.py (corrected decoder, outside src/), s1_check.py (1a, other bodies 501-504), s1_realfly.py (1b; controller numbers fixed
beforehand: 4/s, at most 160 deg/s), s2_score.py (step 2; its table and ranges are the frozen ones). Details fixed in s2: lateral horn SDs below 0.5 Hz are taken as 0.5; the memory-cell strength row compares spikes in 1 s of steady odor with
the recorded 4.9 +- 3.0 spikes per response (the recording's window is UNVERIFIED); FC2 and the receptor input table get no verdict (brightness only; dose not matched).
- Step 1a PASS (s1_check.py, bodies 501-504): ordered 10-80 deg/s comes out at 92-111% at walking orders 6 and 12 Hz (old decoder: 55-60% at 20 deg/s or less). At the slowest walk (3 Hz) 5-10 deg/s come out 33-47% too big (not scored).
- Step 1b running (behind, 48 x 2 walks of 60 s; the body costs ~31 s of computer time per second of walking).
- Step 2 done (s2_score.py; scorecard in out/s2_*.json). Original brains 31-38: first smell relay 1-2 of 12 recordings matched, wind cells 2/8, compass 0/1, steering 1/5, fan-shaped body 0/4; lateral horn, memory outputs and turn
  cells in range (all fitted). Never fitted and wrong in every brain: memory cells fire ~160 spikes per second of odor (recorded 4.9 +- 3.0 per response); compass has no peak of its own. Repaired brains add relay 8-11/12, wind 6-7/8; navigation
  repair adds steering 5/5 and fan-shaped body 4/4; PFNd and PFNv (never fitted) wrong in most.
- nav-fit held-out test: NO, 0 of 4 (nav-fit-PLAN.md, Result). Steering cells pushed 40 Hz on one side: 15.7 +- 4.8 deg/s (recorded 40 +- 16).
- Step 3 with source N31 (the only brain passing its gates, and itself not turning: smell-caused 0.8 deg/s): forcing that firing into the original brains 31-38 gives no turn (s3_N31.json). Expected from a source that does not turn;
  it shows only that this correction's firing is not enough. To be repeated with the recipe-v2 source.
- Seen (nav_phase.py, N31; observation): the goal cells' peak (FC2A) leans 33-41 deg toward the wind side for wind from 45 or 90, not 1:1, and not at all for wind from 0 or 135; smell makes it 1.5x stronger. Original R31: no peak anywhere.
  So in the repaired brain a smell-gated "wind side" signal reaches the goal cells, but the steering cells sum it away (their goal response was never a target).
- Deviation, recipe v2 (decided after the NO, on recordings only, development brains 31-34): add the published steering-cell table by heading AND goal (Mussells Pires 2024 Fig. 3f, 8 x 8, one table for left cells, mirrored for right),
  with the goal cells (FC2) held at a 30 Hz goal peak (assumed size; only brightness is recorded); this replaces the heading-only steering target. Also: memory-cell strength (mem_fit.py), PFNa x3, PFNd and PFNv wind targets, steady
  without a peak, settling step (trim.py). The 40 deg/s stimulation result stays a check, never a target.
- Recipe-v2 gate, written 16:45 before any v2 brain was measured (v_gate.py): every nav-fit gate line unchanged (PFL3 swing 35-64, PFNa own 25-45 and other <= 15, hDeltaK 1.1-1.7, LAL138, DNa02, steady), plus
  goal: whole-brain steering cells with the goal cells held at the 30 Hz goal peak correlate >= 0.8 with the published heading x goal table (columns named vh_pd_subtracted, goal_to_pd_distance, so heading first; left cells as
  published, right cells mirrored, which is the sign the wiring's own column offsets give: left cells' goal column -79 deg from their heading glomerulus, right +79), and their left-minus-right difference across goal offsets is
  within a factor 2 of the table's; steady without a heading peak (no cell changing > 5 Hz). Plus the plan's scorecard rows for the stages the recipe fits. Freeze when 4/4 development brains pass.
- Fresh brains 41-48 started 16:34: smell relay + antennal-lobe settling on the processor (2 lanes), then fit5 on the card after the development chain.
- Recipe v2 on brain 31 (17:10, v_gate.py, out/v_gate_V31_v2.log; before settling): goal table matched (correlation 0.90, left-right size 1.05), steady with and without a heading peak, PFNa 27.5/0, hDeltaK 1.42, LAL138 and DNa02 in
  range; FAIL on one line: steering swing over heading 24.3 Hz (needs 35-64), because v2 replaced the heading-only steering target. Version 3 keeps both targets (nothing else changed). Versions so far: 2 (v2, v3).
  Development brains 31-34 restarted with v3 at 17:14 (dev_chain3.sh). The v2 run on brain 32 was stopped part-way and not used.
- Step-5 walk built 18:35 (s5_walk.py), before any step-5 walk: trial table = draws 0-11, body/plume/wind seed 7000 + k, food 10 mm away at ahead +-15, behind 180 -+15, left 90 +-15, right -90 -+15 deg (odd k first value);
  compass held at a 50 Hz peak at the body's current heading every 20 ms (approved compass stand-in, same peak as the held-still tests); corrected turn decoder; arms 'active' (smell) and 'blind' (undetectable until touched);
  60 s; found = first window with a foot or the mouth on the sugar. Smoke test (brain 31 dev, 0.4 s) runs end to end; its result is not used.
- Recipe v3: brains 31 and 32 fitted and settled without changes; 33 settled after the settling step lowered the input of unrecorded types in 3 rounds (its fit is worse: loss 2.04 against 1.31, PFNa 23.5 Hz in the sub-model). 34 not fitted yet.
  The gate has not been run on any v3 brain.
- PAUSED 20:10 at the owner's request. Saved: 46 of 96 step-1b walks (not read: the count was fixed at 48 per arm), fresh relay fits 41-46, settled 41-44. Stopped part-way and to be redone: settling of 45 and 46, the walks in progress.
  Resume: resume_plan.sh.
- Resumed 23:20 after a normal PC restart; saved files intact.
- Recipe v3 gate (23:47): 32 PASS, 34 PASS, 31 and 33 FAIL on one line (PFNa own-side peak 23.8 and 23.5 Hz, needs 25). Goal table correlation 0.81-0.89, left-right size 0.56-0.97, steering swing 37-48. Gate not moved. Not frozen. No turn was looked at.
- Scorecard on the same brains (out/s2_W.json): the memory-cell step (not the navigation step) broke things the nav gate does not cover: DNa02 one-sided smell +27/+34 Hz (recorded 4-24) in 31 and 32, MBON11/06 rest 41/27 Hz in 34, lateral horn rows
  30-38 of 45. Cause (mem_trace.py): it raised the output cells' sending strength up to 60-fold. So v3's two passes are not "all recording gates" either.
- Recipe v4, written before any v4 brain is measured: memory step mem2.py (output cells' sending strength locked, others held 10x tighter, one-sided smell added, outside re-measured twice), PFNa weight 10 instead of 3; else as v3.
  Gate v4 = the v2/v3 gate unchanged AND, from the scorecard: turn cells 5/5, memory outputs 6/6, memory cells 3/3, wind cells >= 6/8, relay >= 8/12, lateral horn >= 38/45 (the last three = the lowest of the F brains 31-34),
  steering 5/5, fan-shaped body 4/4. The compass row stays outside (the compass is the approved stand-in). Versions so far: 3 (v2, v3, v4).
- v4 memory step on 31 and 32 (out/s2_P.json of 00:20): turn cells 5/5 and memory outputs 6/6 again in both; 31 lateral horn 37 (gate 38); 32's fit ran into a locked state (memory cells ~160 Hz from some starts) after the outside was re-measured.
  v5 = v4 + kicked starts, loop weakened when it runs away, sent-out held 5x tighter. Gate v4 unchanged, and every brain's memory cells must also fall back after a burst (memory cells +60 for a start, mean < 5 Hz 1 s later). Versions so far: 4 (v2-v5).
- v5 (01:20): brain 31 FAIL: PFNa own peak 19.7. The heavier PFNa weight did not raise the peak (pfna_look.py: all 29 cells per side behave alike; the fit trades height against width of the tuning) and made the circuit drift, after which the
  settling step lowered it. Stopped after 31 (32 was fitted, not checked). v6 = v5's memory step unchanged (files reused), PFNa weight back to 3, plus the recorded own-side peak (30.8 Hz at the best of 8 headings) as its own target.
  Gate unchanged; burst line measured with burst.py. Versions so far: 5 (v2-v6).
- Memory cells locked on after a burst in v4 and v5 brains (burst.py: 55-90 Hz one second later, no smell). Cause found and tested (apl_room.py): APL, their only brake, hits the model's 200 Hz ceiling, though the real cell is graded and does not spike.
  Same cell in other units (gain and drive / 10, sending strength x 10): normal firing of every other cell unchanged (largest difference 0.0 Hz), after a burst back to normal. Applied to every brain in the recipe.
  The original and fit5 brains 31 have the same trap: after one smell of vinegar their memory cells stay at 15 Hz with clean air.
- v6 as run from 02:15 (recipe6.sh): v5 memory step -> APL headroom -> 50 steps of fit5's own whole-brain fit on fit5's own recordings with the memory centre and the smell relay locked (polish.py; brain 31: lateral horn mismatch 1.09 -> 0.55 in 5 steps)
  -> navigation fit with the recorded PFNa peak as a target -> settling. Tried and dropped before any check was passed on them: re-balancing the disturbed types (restore.py; ran away when repeated, no gain in one step). Gate unchanged (check6.sh).
- Step 1b PASS (02:45; s1_realfly.py behind 48, out/s1b): real-fly walking model through our body, food behind, 60 s: found with smell 37/48, undetectable 4/48 (34 draws only with smell, 1 only without; needs +20 points, got +69; per body +83, +92, +58, +42).
  Within 12 s: 16/48 against 0/48. The model as a bare point gave 36% against 5%: our body reaches with feet and mouth, so it is easier here. This is the real-fly mark for step 5. Its random turns are part of the model. The ahead walks are not run yet.
- v6 first try on 31: the peak target at weight 3 made the navigation fit unstable (16 resets, loss 2.68 against 1.31 in v3); no check was run on it. v6b = the same with weight 0.3 and steps that shrink to a tenth over the fit. Restarted 03:15. Versions so far: 6.
- v6b gate (05:00): 31 PASS and 34 PASS on every line; 32 FAIL on one line (memory cells 16.1 spikes per odor, at most 10.9); 33 FAIL (goal table .71 and size .12, hDeltaK 1.10 at the edge, PFNa, memory cells 10.99). Burst line 4/4. 2 of 4: not frozen.
  Causes, found on recordings only: (a) the whole-brain refit brought the relay back to 12/12 and with it more input to the locked memory cells (32: 8.8 -> 16.1); (b) the navigation fit kept its best single moment, which in 33 was not where that brain settles (1053 cells still moving).
- v7 (written before any of its results): (a) the refit fits the memory centre along with the rest, with its recorded firing strength as a target (output cells' sending strength stays locked); (b) the navigation fit keeps the version that is best after 3 s of running on its own.
  Same numbers of steps, same gate, all four brains redone from the memory step on. Versions so far: 7.
- v7 gate (07:00): memory cells, relay, lateral horn, steering and burst lines hold in 4/4. Navigation lines: 34 PASS; 31 FAIL (PFNa 200 Hz), 32 FAIL (92 cells not steady with a heading peak), 33 FAIL (PFNa 23.2, needs 25). 1 of 4: not frozen.
  Cause: inside the navigation fit PFNa peaks at 29-30 Hz in all of them; put back in the whole brain, the rest of the brain answers the changed centre and the settling step lowers some of its inputs, so the peak moves.
- v8 (written before any of its results): after v7's steps, up to 3 more rounds of a short navigation fit (400 steps, a third of the step size) that starts from, and measures the surroundings in, the changed whole brain, then settling;
  stops at the first round whose recording lines hold. Same rule for every brain. This is repeated fitting to recordings: passing the recording gate is therefore a condition for the test, not evidence; the evidence is the turn, which no round looks at.
  Choice of the saved version also counts cells that still move. The v7 files are used as round 1. Gate unchanged. Versions so far: 8.
- Step 1b, food ahead (07:17; 48 pairs): found with smell 45/48, undetectable 10/48; within 12 s 34 against 7. Real-fly marks for step 5 are now: behind 37 against 4, ahead 45 against 10 (of 48, 60 s).
- 07:04 the heat guard stopped v8's first start: the card's "busy" reading fails now and then when the card dozes (NVML error 999). That number is only logged, so the guard now ignores its failure; heat and memory readings must still work. Restarted 07:09.
- v8 (stopped 08:00 after two brains): 33 PASS on round 4; 32 FAIL on one line in all four rounds (92-94 cells never rest). Found on no turn: 32's lateral horn swings twice a second once wind comes on; it starts with the short whole-brain refit (restless.py: 0 restless cells before it, 180 after).
- v9 (written before any of its results): (a) after that refit, the brain keeps the largest share of its change (100, 80 ... 0%) with which it still comes to rest (calm.py): 31 100%, 32 40%, 33 100%, 34 60%;
  (b) the settling step looks at the gate's own conditions, reached from clean air, at most 15 rounds. The rest as v8, gate unchanged, all four redone from the navigation fit on. Versions so far: 9.
- v9 gate (10:57): 32 PASS on every line. 31 and 33 pass the navigation lines but miss the fan-shaped-body lines (PFG; 3/4 and 2/4), 34 FAIL (PFNa, hDeltaK, LAL138, wind). 1 of 4: not frozen. Two causes: in 31 and 33 the navigation fit ended in a poor spot (loss 1.75 and 2.45 against 1.33 in 32 and 34; the same step gave
  1.40-1.65 in earlier versions, so it is luck of the start); in 34 the settling step weakened about 1000 moving cells, the fitted centre among them, and broke a good fit.
- v10 (written before its results, after one trial of the settling change on 34: only PFNa still missing, 20.3): (a) up to 3 random starts of the navigation fit, stopping at a loss of 1.5 or less, lowest kept; (b) the settling step leaves the fitted centre alone while cells outside it move (first 10 rounds);
  (c) each round is judged on every recording line of the gate, not only the navigation lines. v9's navigation fits count as the first start. Gate unchanged. Versions so far: 10.
- v10 gate (14:09): 31, 32, 33 PASS on every line; 34 FAIL (PFNa on round 1, worse in later rounds). 3 of 4: not frozen. In 34 the navigation fit is good by itself (loss 1.34) but sets the whole brain swinging (988 cells, LAL and descending cells and back); each later round was built on the damaged one.
- v11 (written before its results): (a) a start counts only if the whole brain is calm with it (at most 100 cells moving before settling), up to 3 starts, else calm first and then lowest loss; (b) a later round builds on the best round so far (fewest lines missed), not on the last one.
  For 31, 32 and 33 both rules choose exactly what v10 chose (kept starts: 18, 0 and 3 cells moving), so their files stand; only 34 is redone. Gate unchanged. Versions so far: 11.
- v11 gate (14:45): 31, 32, 33, 34 PASS on every recording line and the burst line. 4 of 4. **RECIPE FROZEN 2026-12-15 14:50 after 11 versions** (checksums: runs/brain-audit/FROZEN.sha256; code, data and the four practice brains). No turn of any v2-v11 brain had been looked at before this line.
  Fixed at the same moment, before any turn is seen: unrepaired = everything except the navigation fit, settled; scrambled = same navigation fit, same start and number of rounds, recorded numbers on the wrong conditions, never judged or restarted by the check (controls6.sh).
  Step 4 measure and verdict: step4.py (exact one-sided sign-flip test over the 8 brains; swap restores / removes >= half of the mean gap between repaired and unrepaired).
  Order now: step 3 again with the firing of Q31-34 (the first run used a source that did not turn itself), then the fresh brains 41-48: fit5, recipe6.sh, controls6.sh. The recipe stays as it is whatever step 3 shows.
- First look at the turn of the frozen practice brains (14:58, where_lost.py; OBSERVATION, not a test: n = 4, not independently checked, no controls; but no version was chosen by its turn). Smell-caused turn toward the wind: +1.1, +0.5, -4.1, +2.7 deg/s (mean 0.05; step 4 asks >= 8). Input arrives (smell cells 7.7 -> 13.9 Hz both sides, equal).
  LAL138 and PFNa carry the wind side as recorded, mirrored exactly. Lost at two later places, neither covered by a recording in the gate:
  (1) the goal cells FC2 do not point at the wind: with smell their peak sits 21-30 deg to the wind side in 31, but at about 105-138 deg to the WRONG side in 32, 33 and 34 (no gate line; "FC2 swing (no verdict)");
  (2) PFL3 left-right differences of 2-9 Hz move DNa02 by less than 1 Hz (real flies, PFL3 stimulation: 40 +- 16 deg/s; nav_push earlier: ours 9-19).
  So matching every recording in the gate does not make these four brains turn. Step 3 with this source can only fail (the source itself does not turn); it is completed on all eight anyway.
- Positive control for that look (15:24, goal_push.py, OBSERVATION, n = 4): goal cells held by hand at 45 / 90 deg off the heading, vinegar, no wind: all four brains turn TOWARD the goal on both sides and both angles, 2.6, 6.3, 5.9, 8.0 deg/s. So the measure can show a turn and the goal frame has the right sign; the steering is right in direction but weak.
- CORRECTION (15:26): point (2) of the 14:58 note is WRONG for the frozen brains. It quoted nav_push numbers of the old brains N31-34 (9-19 deg/s). Measured in Q31-34 (nav_push_Q.log): steering cells of one side +40 Hz turn the fly 18.4, 33.8, 32.8, 41.3 deg/s, recorded 40 +- 16; 3 of 4 within one SD.
  So one gap is left, not two: where the goal cells (FC2) point when the fly smells food in wind. That direction has no target in the fit and no recording was found, so each fit ends somewhere else. No steering-strength target is needed.
  Also wrong as I told it to the owner: this does not count against "cells fire differently from a real fly's"; it shows that matching the cells that HAVE a recording does not fix the goal cells, which have none.
  Weak point of our own pass line: the 12 deg/s in step 4 is my number, not a recording. The recorded steering table gives at most 10.3 Hz left-right difference, and with the goal set by hand the brains turn 2.6-8.0 deg/s; a correct brain may miss 12. The line stays as frozen; it is reported with this note. At 0.05 deg/s the present brains fail any line.
- Step 3 with the frozen source, 8 of 8 brains: FAIL as expected (source itself does not turn): all firing forced gives 0.62 deg/s smell-caused (0.31 to 2.08; needs >= 8), own firing 0.05, mirrored -0.37, shuffled 0.12.
- 15:50 owner asked whether teaching "goal cells point at the wind while smelling" is cheating. Answer given: by the owner's rule (measured real-fly facts only; two approved stand-ins) yes, it would be a third stand-in; not used. Found instead: the deposited imaging of Kathman 2026 (zenodo 20053990, "2p data structs.zip", 789.2 MB, CC-BY) holds,
  per fly and moment, the activity of each fan-shaped-body column (dff_green), the wind position (calc_windpos), heading and odor. So where the peak of hDeltaC/K sits relative to the wind can be measured. Needs the owner's yes (over 100 MB). Not downloaded; only the two readme files were read.
  Limits: these cells are upstream of FC2, not FC2; the peak may have a different zero point in each fly, then only how it moves with wind and smell can be read.
