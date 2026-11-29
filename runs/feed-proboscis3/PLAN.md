# Does the proboscis test hold with the fixed haustellum hinge? (written before the runs, 2026-11-28)

## What
The same test as runs/feed-proboscis (see its PLAN.md for scene, brain, brake, hand-set values and rules),
rerun after the haustellum hinge was moved into the overlap of the rostrum and haustellum meshes
(commit c3c41f0; the labellum no longer looks detached). Full extension now drops the tip about 0.28 mm
and moves it 0.13 mm forward (before: 0.44 and 0.20), so earlier numbers may shift.
Brain-driven proboscis only: NO foot-on-sugar stand-in (`proboscis_leg_extension` not set).
Conditions: `sugar`, `bitter_any`, `none_any`, and the control `sugar_frozen` (real tip, proboscis never
extends). 16 NEW seeds per condition: 780-795. Run with
`scripts/feed_proboscis_test.py --study hinge ...`, one brain run at a time (`run_batch.py --parallel 1`).

## Fixed before running (unchanged from runs/feed-proboscis; NOT tuned)
extension at 40 spikes/s, rise 0.15 s, fall 0.20 s, smoothing 0.1 s, touch height 0.7 mm, servo kp 0.5,
swing sizes 1.24 / 1.59 rad, hinge shift 0.125. If a run crashes from a code or machine error (not a
result), the same seed is rerun; no rule changes.

## Pass rules (all six, identical to runs/feed-proboscis; judged once with `--study hinge summary`)
R1 sugar: at most 4 of 16 runs without labellum contact.
R2 sugar: at least 4 contact runs and eaten in >= 75 % of them.
R3 bitter: at least 3 contact runs and eaten in at most 1.
R4 plain: at least 3 contact runs and eaten in 0.
R5 in at least 75 % of sugar runs that ate, extension reached >= 0.5.
R6 bitter and plain runs: extension stays below 0.2 in all runs.
Reported, not judged: frozen control's misses and meals; contact times; closest distances; whether
sugar misses are the same seeds as the frozen control's.
The rules are not changed after the result.

## Result (judged once, 2026-11-29, rules R1-R6 on the sugar, bitter_any and none_any runs, seeds 780-795): primary NOT MET (R1 and R2 failed)
The sugar_frozen control is reported, not judged, and was still queued for a brain slot behind other
helpers' runs when the rules were judged; the judging does not use it (its numbers are added below
when they exist). The judging used `scripts/feed_proboscis_test.py` `summary()` with the control
left out, nothing else changed.
Contact runs (labellum tip in the food) out of 16: sugar 11, bitter 11, plain 11 (before, seeds 740-755: 10, 10, 10).
R1 FAILED: 5 of 16 sugar runs without contact (seeds 783, 787, 789, 792, 795); needed at most 4.
R2 FAILED: sugar eaten in 8 of 11 contact runs (73 %); needed 75 %. The 3 contact runs that did not
eat (788, 793, 794) touched the food for only 0.10, 0.02 and 0.02 s; the 24 proboscis motor neurons
fired no spike and the proboscis stayed at 0.00. The 8 that ate had 11-52 spikes per 0.2 s, ate
0.26-0.72 s after first contact, and reached extension 0.57-0.94.
R3 met (bitter eaten 0 of 11), R4 met (plain eaten 0 of 11), R5 met (extension >= 0.5 in all 8
meals), R6 met (extension 0.00 in all 32 bitter and plain runs).
Control `sugar_frozen` (reported only, finished 2026-11-29 after the verdict; no rule changed): contact
in 11 of 16 runs, eaten in 8 of 11, extension 0.00 in every run. The 5 runs without contact are
the same seeds as in `sugar` (783, 787, 789, 792, 795), and the same 8 runs ate. So the proboscis
extension changed nothing about which runs reached the food: contact comes from the walk and the
real tip position, not from the movable proboscis. All 64 jobs ran, none failed.
Reading: the same as runs/feed-proboscis. The brain tells sugar from bitter and plain food and
drives the proboscis only for sugar, but the proboscis extends only after the first taste, so it
does not add reach for the first touch (misses stay at 5 of 16, as in brake2 before the
proboscis). The shorter reach of the fixed hinge did not change that. Misses and short touches
are the part still to explain: the fix that works is a real mechanism (what makes a real fly
extend the proboscis toward sugar it has felt with its legs), not a stand-in.
