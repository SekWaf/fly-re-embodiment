# Put the left-out goal-circuit connections back (owner: "Yes, clear all, then continue", 2026-12-15 22:18)

Written before any run of part A or B. Frozen recipe v11 files are not edited; the repair lives in new files. Fresh brains 41-48 stay unused (held out). Fresh fit paused.

## What the papers say (Lanz 2026, read again tonight)
PFG and hDeltaK form a ring with SLOW excitation (PFG: tyramine, MIP, DH31) and fast inhibition from FB5V / FB6M. When hDeltaK is freed from inhibition (smell, straight runs) the ring locks the heading the fly has AT THAT MOMENT. Otherwise PFG follows the compass and hDeltaK is silent. So this ring, as published, stores a heading; it does not work out where the wind comes from.
**Expectation written down first: the repair should give a working goal memory. It may NOT by itself make the fly turn into the wind.**

## Part A: what do real goal cells do in smell when the fly is NOT facing the wind? (Siliciano 2026, 6 flies, FC2 + EPG)
- Question: inside the smell, do FC2 lean from the current heading toward upwind?
- d = FC2 angle minus EPG angle, minus its own mean in the pre-smell clean-air period (per fly). Samples: inside the strip, walking, heading 45-135 deg off the wind, heading 0 = upwind.
- Measure per fly: lean = slope of d on (-heading), i.e. 0 = goal is the current heading, 1 = goal is upwind. Same for 0-2 s after entry and for later.
- Controls: (1) planted: FC2 replaced by a made-up goal at upwind with the fly's own FC2 noise must give ~1; by the current heading ~0. (2) FC2 moved in time by 60-300 s gives the chance spread. (3) outside the strip, 5 s before a return: FC2 must lead toward the boundary, as published.
- Rule (n = 6 flies, 95% t interval): upwind goal if the lower end > 0.25; current heading if the upper end < 0.25; otherwise undecided.
- Cannot show: cause; and inside a narrow strip "upwind" and "back toward the edge I came from" can point the same way.

## Part B: the repair
- Added contacts: PFG -> hDeltaK, ExR3 -> hDeltaK, FB6A/D -> hDeltaK, true contact counts from the map, slow and excitatory (the direction recorded in living flies). Only onto hDeltaK, the only target where anyone measured it. Everything else these cells touch stays left out and is listed as not repaired.
- Three strengths, one per input type. ExR3 and FB6A/D: set so their effect on hDeltaK, relative to that brain's own FB6M effect, equals the recorded ratio (+2.14 and +2.55 against -4.01 mV). PFG: the published ratio, ring excitation 3.5 x compass input.
- Arms per practice brain Q31-34: as frozen; repaired; repaired with PFG contacts shuffled among hDeltaK cells (same total). Same settings and starts.
- Measures, fly held still: (1) push tests: sign of each of the five inputs; (2) heading memory: compass at one of 8 headings with smell, then the compass turned 90 deg: does hDeltaK keep the old angle (recorded rotation gain of hDeltaK < 0.75)? (3) calm: no cell type above the frozen gate's limits; (4) the smell-caused turn, both wind sides mirrored, front and behind.
- Pass for the repair: (1) 5/5 signs, (2) and (3) in 4/4 brains, and the shuffled arm must fail (2). Turn (4): reported, pass only if the mean over 4 brains has its lower 95% end above 0 and swaps with the wind side; the goal stays >= 8 deg/s.
- Against the idea: the shuffled ring does just as well, or the repair makes the brain restless.

## Result A (23:00): undecided by the rule; a goal fixed at upwind is excluded
First pass (angles computed by me, offset from the pre-smell period): lean -0.19 (95% -0.99 to 0.61), n 6. Positive control only half there (lead toward the boundary 0.18, 95% -0.09 to 0.44).
DEVIATION 1 (after seeing that): authors' own angles, offset from all clean-air walking. Lean -0.05 (-0.43 to 0.33); lead toward the boundary 0.16 (-0.00 to 0.33). Planted upwind goal 0.99, planted heading 0.01.
So: real goal cells in smell stay near the current heading; "goal = upwind" (1.0) is outside both intervals; a small lean cannot be ruled out. Logs out/sil_goal.log, out/sil_goal_auth.log.

## Before part B (lo_probe.py, observation)
Contacts found: PFG 4,790 from 18 cells, ExR3 2,092 from 2 cells, FB6A/D 3,465 from 8 cells, onto 32 hDeltaK cells. (FB6A/D are in the model already as inhibition; that stays, the recorded slow excitation is added: the recording shows brief inhibition, then slow excitation.)
DEVIATION 2 (before any repaired run): "ring = 3.5 x compass input" does not fix the strength. hDeltaK -> PFG is about as strong per Hz as the compass in our brains, and a ring only remembers when its loop gain is near 1. So the PFG strength is scanned (0, 1, 2, 4, 8, 16), with hDeltaK -> PFG as fitted or x 3.5, and chosen as the SMALLEST that holds the old angle (hDeltaK rotation gain < 0.75, recorded) in that brain. The memory test is then no longer an independent check; calm, the shuffled arm, the push signs and the turn still are.

## Scan result (observation, n = 4): strength alone cannot repair it
- As fitted, hDeltaK and its PFG partners prefer OPPOSITE headings in all four brains (179, 180, -175, 178 deg; agreement 0.83-0.94; lo_col.py). With the contacts back, hDeltaK is pulled round by about 180 deg at strength 2-4 and the ring then runs to its ceiling (lo_ring.py). Low rotation gain there is not a memory: the peak is turned round, weak or saturated.
- Why (lo_why.py): PFG is right, it points where its direct compass contacts say (-2 to 4 deg). hDeltaK takes its heading mostly from PEN2 (4 of 4), because its largest real input, PFG, was missing when the strengths were fitted. Lanz 2026 also names PFG, not hDeltaK, as the cell type with direct compass input.
- So the frozen navigation step fitted the right numbers onto a circuit with a missing half.
DEVIATION 3: the navigation centre is fitted again with the contacts in, for the practice brains only, with the same recorded targets plus the push tests. Nothing about turning, upwind or a goal direction is a target. Fresh brains stay unused.

### The refit (nav3.py), written before its first run
nav2.py unchanged (all its recorded targets) plus, all from Lanz 2026: (a) contacts PFG, ExR3, FB6A/D -> hDeltaK in, one strength each; (b) push tests: effect on hDeltaK of FB5V : ExR3 : FB6A/D = 0.83 : -0.53 : -0.64 of FB6M's (steady state; FB6M at least -5 Hz, size ASSUMED, the recording is in mV); (c) hDeltaK and PFG share one peak (correlation over headings >= 0.8; the paper shows a shared peak, the 0.8 is ASSUMED); (d) the brakes FB5V and FB6M fire in clean air (>= 5 Hz, ASSUMED) and fall in smell (to half or less, ASSUMED; the recording is in brightness only).
Start: each brain's frozen Q file. Then trim.py and the full frozen gate, both with the ring in (with_ring.py). One control arm per brain: the same refit with PFG contacts dealt to random hDeltaK cells.
Then, not fitted: memory test (compass turned +-90 deg, 4 s), smell-caused turn with both wind sides (s3_swap conditions).

## Result B (2026-12-16 06:40): the repair as tried does NOT pass, and it does not make the fly turn
Refit loss 1.5, 1.2, 1.5, 3.2 (shuffled arm 1.2, 1.2, 1.2, 99.8: that refit failed, so the shuffled arm has 3 usable brains).
1. Push signs: 4 of the 5 inputs match after the refit, but these were FITTED (FB6M and FB5V down, ExR3 and FB6A/D up). PFG's own push was not tested; the recording is mixed, so it gives no sign to match.
2. hDeltaK and PFG now share one direction (fitted).
3. Memory (not fitted): FAIL. After the compass turns, hDeltaK follows it within about 6 s in 3 of 4 brains (rotation gain in smell 0.45 -> 0.77, 0.43 -> 0.88, 0.37 -> 0.91); that is the slow synapse lagging, not a stored heading. Brain 33 reaches 0.48. The SHUFFLED ring lags just as well (0.87, 0.68, 0.96), which the plan named as a result against the idea.
4. Full frozen gate with the ring in: 34 passes; 32 and 33 miss the hDeltaK smell line; 31 misses that and PFNa. Settling: 31, 33, 34 still had moving cells by trim.py's test.
5. Smell-caused turn toward the wind: frozen 0.05 deg/s (95% -4.6 to 4.7); repaired 1.54 (-0.33 to 3.40; 3.2, 1.1, 1.4, 0.5); shuffled 0.73 (0.03 to 1.43). Needs >= 8. FAIL; repaired minus shuffled over the 3 usable brains 1.08 (-3.0 to 5.2).
Limits: one random start per brain (the frozen recipe uses up to 3 starts and 4 rounds), n = 4; several target sizes were assumed. A fuller fit might pass the gate; nothing here says it would give the turn. No held-out brain was used.

### CORRECTION to result B (2026-12-16 08:05, after the independent check)
- The shuffled control was INVALID: those brains were refitted with scrambled PFG contacts, but the settling, memory and turn tests put the real contacts back. Every "shuffled" number in B (memory and turn) is withdrawn. Rerun: with_ring.py with SHUF=1 rebuilds the same scramble as the refit (brains 31-33; 34's shuffled refit failed), new files lz_3x.
- Memory was judged at the wrong time. The rule fixed beforehand is hDeltaK rotation gain < 0.75 at 4 s: the repaired brains give 0.67, 0.72, 0.43, 0.64, so 4/4 MEET it. At 6 s (added later) three have drifted to 0.77, 0.88, 0.91. Only 4 of the planned 8 headings were run. Rerun with all 8 for repaired and scrambled; the rule stays: repaired < 0.75 at 4 s in 4/4, and scrambled must not be.
- "Because PFG was missing" is the likely reason for the opposite halves, not proven: the refit changed several inputs and rewarded alignment.

### Corrected result (2026-12-16 11:15; supersedes points 3 and 5 of result B)
hDeltaK rotation gain in smell at 2 / 4 / 6 s, all 8 headings. Rule: < 0.75 at 4 s in 4/4 repaired brains, and scrambled must not be.
| brain | repaired | scrambled (correct wiring this time) |
|---|---|---|
| 31 | 0.53 / 0.79 / 0.86 | 0.63 / 0.91 / 0.97 |
| 32 | 0.38 / 0.75 / 0.90 | 0.55 / 0.80 / 0.85 |
| 33 | -0.04 / 0.18 / 0.23 | 0.68 / 0.93 / 0.98 |
| 34 | 0.44 / 0.78 / 0.94 | refit failed |
Memory: FAIL (1 of 4 clearly meets it). The scrambled arm does fail, as it should, so the earlier sentence "scrambled does just as well" was wrong: the real contacts slow the drift a little, but only brain 33 holds its heading.
Smell-caused turn, deg/s: scrambled 0.25, 0.92, 1.23 against repaired 3.22, 1.05, 1.35 in the same brains (difference 2.97, 0.13, 0.12; n = 3, below the 4 pairs needed for a claim). The repaired turn stays far below 8.
Scrambled brains 31 and 32 had not fully settled.
