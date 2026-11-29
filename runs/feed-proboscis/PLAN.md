# Does a movable proboscis, driven by the brain's motor neurons, get more meals to the food and still tell sugar from bitter? (written before the runs, 2026-11-28)

## What
The scene, brain, seeds style and leg-sugar brake of runs/feed-brake2 (one food 3.5 mm ahead; sugar,
bitter and plain food; bitter and plain food brake too so only the brain can refuse them), with
`proboscis = true`: rostrum and haustellum joints on the body (ranges from the flybody model), extension
driven by the 24 proboscis motor neurons' spike rate (`ProboscisReadout`), and taste contact computed
from the real labellum tip (mesh tip of the haustellum; tip must be within 0.7 mm of the ground, hand-set).
Code: src/fly_reembodiment/proboscis.py, scripts/feed_proboscis_test.py. 16 new seeds per condition (740-755).

Conditions: `sugar`, `bitter_any`, `none_any` (as in brake2) and a control `sugar_frozen` (real tip
position, proboscis never extends) to separate "the tip is really further forward" from "extension".

## Why
The old mouth point (the haustellum hinge) was a stand-in for the labellum; 5 of 16 sugar runs per food in
runs/feed-brake2 never touched the food. Owner rule: fix the body, do not invent behaviour.

## Fixed before running (hand-set, no measurement found; NOT tuned on these seeds)
full extension at 40 spikes/s from all 24 neurons; rise 0.15 s, fall 0.20 s; rate smoothing 0.1 s;
touch height 0.7 mm; servo kp 0.5. Extension swing sizes = flybody range sizes (rostrum 1.24 rad,
haustellum 1.59 rad). No closed-loop run was made before this plan (only body-only checks of the joint
geometry and unit tests); the whole-brain loop with the proboscis is first run in this test. If a run
crashes from a code bug (not a result), the bug is fixed and that same seed is rerun; no rule changes.

## Pass rules (all six, judged once with `scripts/feed_proboscis_test.py summary`)
R1 sugar: at most 4 of 16 runs without labellum contact (before: 5 of 16 in brake2).
R2 sugar: at least 4 contact runs and eaten in >= 75 % of them.
R3 bitter: at least 3 contact runs and eaten in at most 1.
R4 plain: at least 3 contact runs and eaten in 0.
R5 proboscis really extends: in at least 75 % of sugar runs that ate, extension reached >= 0.5.
R6 bitter and plain runs: extension stays below 0.2 in all runs.
Reported, not judged: the `sugar_frozen` control's misses and meals; contact times; closest distances.
A new idea means a new plan on new seeds; the rules above are not changed after the result.

## Result (judged once, 2026-11-28 evening, `scripts/feed_proboscis_test.py summary`, seeds 740-755): primary NOT met (R1 failed)
Contact runs (labellum tip in the food) out of 16: sugar 10, bitter 10, plain 10, sugar with a frozen
proboscis 10. So 6 of 16 sugar runs missed the food (before: 5 of 16); R1 needed at most 4.
R2 met: sugar eaten in 10 of 10 contact runs (0.10-0.44 s after contact; 10-57 motor-neuron spikes per
0.2 s). R3 met: bitter eaten 0 of 10. R4 met: plain eaten 0 of 10. R5 met: extension reached 0.65-0.94
in all 10 sugar meals. R6 met: extension stayed 0.00 in all bitter and plain runs (the 24 motor
neurons fired no spike). One job (bitter_any749) crashed on a memory error while loading the brain
(a machine problem, not a result); it was rerun on the same seed after deleting the partial folder.
Reading: the brain decides and drives the extension correctly (eats sugar only, proboscis out only
for sugar), but extension does not reach more food. The control with a frozen proboscis has the
same 10 contact runs: every miss is the same seed in all four conditions, because the trajectory
up to the first contact does not depend on the proboscis. The proboscis extends only after the
brain has tasted sugar, so it cannot extend the reach for the first touch.
Exploratory (looked at after the verdict, not a rule): in all 6 sugar misses the fly's feet stood
on the sugar for 2.6-2.7 s of the 3 s while the tip passed 0.96-1.22 mm from the food centre
(patch radius 0.8 mm), i.e. 0.16-0.42 mm outside the edge. In the real fly, sugar on the legs makes
the proboscis extend (Thoma et al. 2016); the brain data hold no pathway for that (nerve cord
absent), so a stand-in for it is tried on new seeds in runs/feed-proboscis2/PLAN.md.
