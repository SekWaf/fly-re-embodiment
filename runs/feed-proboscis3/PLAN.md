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
