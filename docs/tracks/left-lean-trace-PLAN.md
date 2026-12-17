# Where does the left lean come from? (MaleCNS), plan

Written 2026-12-05 17:15 PT before any run, under the owner's unbiased-test rules (AGENTS.md).
Follows `still-fly-smell-sides-PLAN.md`: with equal smell on both antennae the left DNa02 fires
about 5 spikes in 2 s and the right about 0.2, while the DM1/VA2 relay cells are near balanced.

## Question
Which cells between the smell relays and the turn cells fire unevenly left vs right when both
antennae get the same smell, and does switching them off remove the left lean?

## Stage 1: find lopsided cells (observation, ranks candidates only)
Same brain, settings, levels (0.044, 0.17), arms (none, left, right, both), seeds 1-16 and 2 s
trials as the still-fly test, rerun with every cell's spike count saved.
For every cell type with cells on both sides: left-side and right-side spike sums in the
"both" arm minus the "none" arm, per seed. A type is a candidate if
(a) |left - right| > 2 SE over the 16 seeds at level 0.17,
(b) the larger side fires at least 5 spikes per trial on average, and
(c) it lies on a path from the smell relay cells to DNa02: it receives smell-driven input
    (fires more in "both" than "none") and reaches a DNa02 within 3 synaptic steps in the wiring.
Candidates are ranked by how many synapses link them, directly or in two steps, to the left
DNa02 versus the right DNa02.

## Stage 2: test the top candidates (the causal test)
For each of the top 3 candidate types (fewer if fewer qualify), run the "both" and "none" arms
at 0.17 with that type switched off on BOTH sides (symmetric, so the test itself adds no side),
seeds 1-16. One factor: the switched-off type; everything else identical.
Measure: left DNa02 minus right DNa02 spikes in "both" minus "none" (the lean).
Pass rule, fixed now: a type "carries the lean" if switching it off reduces the lean by at least
half in mean AND the reduction exceeds 2 SE (paired by seed), while the DM1/VA2 relay cells still
fire within 20% of their unswitched counts (so the smell still arrives).
Against: no candidate reduces the lean by half; then the lean is spread over many cells or
arises elsewhere (reported as such).
Mirror check (rule 2): for any type that carries the lean, also run the left-only and right-only
arms with it switched off, to see whether the right turn cell now answers right smell.

## What it cannot show
Switching a cell type off is a diagnostic, not a model change; a type that carries the lean
may do so because it is mistraced on one side, or because the real fly is lopsided there too
(the map alone cannot tell). Constant smell, held-still fly, 2 s windows, one brain with
different input noise per seed. Turn-cell side is the soma side (untested assumption).

## Amendment 1 (17:25 PT, while stage 1 runs, before any result is read)
Wiring detail for (c) and the ranking, fixed now: a "synaptic step" uses connections of at least
5 synapses; signs from the MaleCNS consensus transmitter as in the brain model (acetylcholine +,
GABA / glutamate / histamine -). Ranking = signed synapses onto left DNa02 minus onto right DNa02,
summed over the type's cells on each side, direct plus two-step (product of the two
connections' signed synapse counts, divided by the middle cell's total input).

## Amendment 2 (17:40 PT, after the independent plan review, before any result is read)
Replaces the stage 1 candidate rule and tightens stage 2.

Stage 1 (one smell level per folder; level 0.17 decides, 0.044 reported):
- Score each two-sided cell type by its **lean push** = sum over its cells of (evoked firing in
  "both" minus "none", mean over seeds) x (signed drive onto the left DNa02 minus onto the right
  DNa02), drive = direct plus two-step signed synapses (>= 5-synapse connections; the two-step term
  divided by the middle cell's total input over all connections). Positive push = toward left.
- Candidates: the 3 types with the largest positive push, excluding DNa01/DNa02 themselves.
  Smell-suppressed cells (negative evoked firing) are allowed. Lopsided firing (left vs right,
  per cell, with unequal cell counts flagged) is reported for context, not used to select.
- Report the share of >= 5-synapse connections with no sign (transmitter unclear or modulatory).

Stage 2 (level 0.17, "both" and "none" arms, seeds 1-16, each switched-off type run in its own
process together with an unswitched baseline rerun in the same session):
- Matched control: one non-candidate type with similar cell count and similar evoked firing
  whose lean push is near zero, switched off the same way.
- A type "carries the lean" if all hold:
  (1) the lean (left DNa02 minus right DNa02, "both" minus "none") falls by at least half, with
      the fall larger than 2 x the Welch standard error of the difference of the two means
      (not paired: any change reshuffles a trial);
  (2) total DNa02 firing (left + right) in "both" stays at least 50% of the baseline, and the
      left share (left / (left + right)) moves toward one half, so the result is not just
      silencing the turn response;
  (3) DM1/VA2 relay firing stays within 20% of baseline;
  (4) the matched control does not meet (1).
- Left and right DNa02 counts are reported separately. Mirror check (left-only, right-only)
  runs for any type that carries the lean and for the matched control.

## Stage 1 outcome and stage 2 choices (17:55 PT, before stage 2 runs)
Level 0.17: left DNa02 +4.9 evoked spikes, right -0.1. Top positive lean push (excluding
DNa01/DNa02): LAL011 (1 cell per side; left 10.6, right -0.1 evoked spikes), DNae007 (9.5 vs 0.9),
AOTU019 (58.4 vs 50.0). Many lateral-accessory-lobe cells fire more on the left (LAL030_a 44.9 vs
8.8, LAL144 58.9 vs 29.1). Unsigned share of >= 5-synapse connections 2.3%.
Matched control: CRE004 (1 cell per side, 14.4 vs 14.6 evoked spikes, lean push 1.5).
Stage 2 runs: baseline, LAL011, DNae007, AOTU019, CRE004, each switched off on both sides.

## Result (18:45 PT; scored by `scripts/left_lean_stage2.py`, reproduced by the independent reviewer)
Picture: `docs/results/2026-12-05-left-lean-switch-off.png`. All replicate checks identical.

Equal strong smell (0.17), "both" minus "none", 16 seeds; lean = left DNa02 minus right DNa02.

| Switched off (both sides) | Lean | Fall from baseline (Welch SE) | DNa02 left / right in "both" | Carries the lean? |
|---|---|---|---|---|
| nothing (baseline) | 5.00 | - | 5.19 / 0.19 | - |
| LAL011 | 2.81 | 2.19 (0.74) | 2.94 / 0.06 | no (44%, under half) |
| DNae007 | 3.81 | 1.19 (0.73) | 3.88 / 0.19 | no |
| AOTU019 | 11.31 | -6.31 (0.92) | 11.94 / 0.69 | no (lean doubled) |
| CRE004 (control) | 5.50 | -0.50 (0.79) | 5.31 / 0.00 | control clean |

Reading, with the reviewer's corrections:
- No single cell type carries the lean. LAL011 accounts for about 40% (about 3 SE), not a
  majority: inconclusive against the half rule. Because the right DNa02 sits at its floor
  (about 0.2 spikes), the lean is essentially the left DNa02's response, so removing any input
  that drives the left DNa02 lowers it; the test cannot separate "carries the asymmetry" from
  "carries the left excitation". The rule-2 guard (left share toward one half) is weak at that floor.
- Post-hoc, not pre-registered (stage-1 firing x wiring): excitatory drive onto the left DNa02 is
  about twice that onto the right (synapses x spikes, no conductance weighting), mainly from left
  LAL/DN cells (DNae007, LAL030_a, LAL011, SIP022) that fire more on the left. Both DNa02s get
  strong inhibition from the opposite-side AOTU019 and the same-side PS059.
- The crossed inhibitor AOTU019 restrains the left response (removing it doubled the left DNa02),
  so it does not amplify the lean; a winner-take-all reading is contradicted.
- The candidate cells and the control are about equally traced left and right (input synapses
  within about 10%), so a half-traced cell does not explain the lean.
- Not shown: two types silenced together; whether the left excess starts at the receptor level
  (883 left vs 1343 right annotated receptor cells) or between the relays and the LAL.
