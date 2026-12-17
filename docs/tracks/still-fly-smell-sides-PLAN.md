# Still-fly smell sides test (MaleCNS), plan

Written 2026-12-05 before any run, under the owner's unbiased-test rules (AGENTS.md).

## Question
When smell reaches only one antenna, do the brain's turn cells answer on the matching side,
or do they always favour the left (as the walking pilot suggested)?

## Brain and input (identical to the hungry walking pilot)
Brain and senses built from the config of `runs/hungry-pilot/active-24001/manifest.json`
(MaleCNS v1.0, mirror fill-in, measured antennal lobe, measured ORN responses with 8 Hz resting
rate, smell and sweet hunger 24 h, wind input off). No body. The fly is held still: the smell
level at each antenna is set directly and held constant.

## Arms (one factor: which antenna gets smell)
- none: 0 / 0
- left only: c / 0
- right only: 0 / c (the mirror of left only)
- both: c / c

Two smell levels c from the pilot's own antenna values: 0.044 (median) and 0.17 (90th
percentile). 8 seeds (0-7) per arm and level, the same seeds in every arm; 2.0 s per trial;
brain state and receptor adaptation restored to the same start before every trial.
Total 64 trials.

## Measures
- Input arrival (rule 4): receptor (ORN) spikes on each side, and DM1/VA2 relay (PN) spikes on
  each side.
- Turn cells: DNa01 + DNa02 spikes, left and right; turn signal = left minus right.
- Walking cells: DNg97 + DNg100 spikes.

## Pass rules, fixed now
1. Input check passes if, in left-only and right-only, receptor spikes on the stimulated side
   are at least 2x the other side in 8/8 seeds at both levels. If it fails, the turn-cell result
   is not interpreted.
2. "Turn cells follow the smell side": the turn signal is higher in left-only than in
   right-only in at least 7/8 seed pairs at a level, AND its sign flips (left-only above zero,
   right-only below zero in mean).
3. Against the idea ("fixed bias"): the same side dominates in both left-only and right-only.
4. A difference counts only if it exceeds the seed-to-seed spread (paired, 8 pairs).

## What it cannot show
Constant smell, not a flickering plume; no wind; no body feedback; whether a real fly would turn
at these levels; the 2 s window may miss slower effects. The receptor side is the annotated
nerve-entry side of each receptor cell in MaleCNS (left 883 vs right 1343 receptor cells
annotated, a known imbalance noted before running).

## Amendment 1 (2026-12-05 13:55, before any full result; after the one-seed 0.4 s smoke trial)

An independent reviewer (rule 9) found flaws in the scoring. The first full run was stopped
after 2 trials, unread, and replaced by this design. Changes:

- **Seeds:** 1-16 (seed 0 was seen in the smoke trial), 16 per arm and level, 128 trials, run as
  one process per level. A replicate check reruns the first trial and must give identical counts.
- **Turn signal:** the project's own motor weighting, 4 x DNa02 + 1 x DNa01, left minus right
  (motor.py; Rayshubskiy et al.). The unweighted sum and DNa02 alone are also reported.
- **Baseline:** every arm's turn signal is taken relative to the no-smell arm of the same seed.
- **Rule 1 (input arrives):** uses the DM1/VA2 receptors (the vinegar-responding types), not
  all receptors, because the 8 Hz resting rate of the 1.5x more numerous right-side receptors
  would hide a one-sided input. Stimulated side at least 2x the other in all 16 seeds.
- **Rule 2 (follows the smell side):** at a level, (a) the baseline-relative turn signal in
  left-only minus right-only is above zero in at least 12/16 seed pairs (ties count against),
  (b) its mean exceeds 2 standard errors, and (c) left-only is above zero and right-only below
  zero in mean.
- **Rule 3 (fixed bias):** left-only and right-only baseline-relative signals have the same sign
  in mean and each exceeds 2 standard errors.
- **Neither rule met:** reported as "no clear side response at this level" (too few spikes).
- **Cannot show, added:** left-only and right-only are not true mirrors (883 vs 1343 annotated
  receptor cells; 409 receptor cells without a side get no input); the 16 seeds are repeats of
  one brain with different input noise; each trial starts from rest at stimulus onset; nothing
  here tests that the walking run's physical left antenna feeds the brain's left receptors.

## Result (2026-12-05 14:40; scored by `scripts/still_fly_smell_sides_summary.py`, checked by an independent reviewer)

Picture: `docs/results/2026-12-05-still-fly-smell-sides.png`. Replicate check identical in both runs.

| Smell level | Rule 1 input arrives | Pairs left-only > right-only | Left-only signal (mean, SE) | Right-only signal (mean, SE) | Verdict |
|---|---|---|---|---|---|
| 0.044 (pilot median) | pass, 16/16 each side | 7/16 | +1.8, 0.7 | -0.3, 0.9 | no clear side response |
| 0.17 (pilot 90th pct) | pass, 16/16 each side | 16/16 | +21.9, 2.0 | -2.3, 1.4 | rule 2 met (follows the smell side) |

Signal = 4 x DNa02 + DNa01 spikes, left minus right, over 2 s, relative to the no-smell arm.

Wording limits from the review:
- Rule 2 passes, but the right-only response is under 2 SE: the right turn cell barely answers
  (right DNa02 +0.4 spikes), so "the turn cells swap sides" would overclaim. Left smell gives a
  clear left response (left DNa02 5.5 vs 0.06 spikes).
- Not pre-registered: with equal smell on both antennae, left DNa02 fired 4.1 (weak) and 5.2
  (strong) spikes vs right 0.19, while neither one-sided arm responded at the weak level, so the
  response is strongly nonlinear in total input and leans left. This is left-cell spiking of a
  held-still fly at constant smell (about 2.5 Hz), not a measured turn.
- The DM1/VA2 relay cells (2 per side) are near balanced with both antennae (472 vs 498 at 0.17),
  so the lean may arise later in the path: a lead, not tested (other relay and local cells and
  the receptor-to-relay weights were not measured).
- Turn-cell side is the soma side, the same assumption as the walking motor mapping; untested.
