# Lean trace PLAN (2026-12-10, owner "Trace the lean")

## Question

With the left antenna's missing smell cells mirrored in (D-FLY-11 A), each antenna sends the brain
about the same number of receptor spikes, yet smell on the right antenna alone drives the vinegar
relay cells (uniglomerular PNs of the 12 vinegar glomeruli) about 2.7 times as much as smell on the
left alone (94.2 ± 11.8 vs 34.7 ± 4.9 spikes, mirror on, 6 seeds). Where does that lean come from:
the receptor cells' own output wiring, or further down (relay and local cells)?

## Wiring observation before the test (not a test)

`runs/lean-trace/wiring.py`, mirror on, vinegar-weighted direct receptor -> vinegar relay synapses:
left receptors 4.96 M same side + 3.18 M opposite side = 8.14 M; right receptors 5.80 M + 3.71 M =
9.51 M (1.17 x). Per glomerulus the left receptors still make fewer relay synapses than the right in
most right-heavy types even after mirroring (e.g. DL2v same side 2,869 vs 4,587; VA3 1,846 vs 2,804),
because the original left cells carry fewer synapses per cell. Relay-cell counts are 30 left / 29
right and their total input is similar per side. A 17% wiring gap is far smaller than the 2.7 x
response gap, so the relay cells may be amplifying it near their firing threshold (they fire only
about 1 spike/s each here). This suggests, but does not show, a receptor-wiring cause.

## Arms (held still, one factor: which side's receptor output wiring each antenna uses)

All arms use the Stage 1 harness of `runs/mirror-left-orns/stage1.py` unchanged: same brain and
settings (speed anchor, hunger, measured antennal lobe), same six development seeds
61046001-61046006, odors left only (0.01, 0), right only (0, 0.01), none; 2.0 s, first 0.5 s discarded.

1. `on`: D-FLY-11 mirror on (the current reference), rerun for matched code.
2. `swapL`: diagnostic. Every left receptor cell's outputs are set to zero and the left antenna gets a
   mirrored copy of every right receptor cell (all ORN types), built with the same mirror rule as
   D-FLY-11. Both antennae then have the right antenna's receptor wiring.
3. `swapR`: the mirrored arm of 2. Every right receptor cell's outputs are zeroed and the right
   antenna gets a mirrored copy of every left receptor cell. Both antennae have the left wiring.

Arms 2 and 3 are diagnostics only, off by default, not proposed as model changes.

## Measures

Per seed: E_side(odor) = vinegar relay spikes on that side minus the same seed's no-odor count;
T(odor) = E_left + E_right; lean lambda = ln((T(right) + 1) / (T(left) + 1)). Mean ± SD over 6 seeds.
Also reported, not scored: same-side and opposite-side parts, DNa02 left-minus-right.

Input check (rule 4), each arm: stimulated-side receptor spikes above baseline are within 10% between
left-only and right-only odor (mean over seeds), and opposite-side changes are under 1% of that.

## Decision rules (frozen)

- Receptor wiring explains the lean: in both swap arms mean |lambda| < 0.2, and the paired drop
  lambda(on) - lambda(swap) exceeds one SD of the paired differences in both.
- The lean lies downstream of the receptors: in both swap arms mean lambda > 0.4 (right odor still
  > 1.5 x left).
- Anything else: mixed or unresolved, reported as such.
- Counts against the receptor-wiring idea: either swap arm keeps mean lambda > 0.4.
- A failed input check makes the arm unscorable.

## What it cannot show

Whether the walking fly then steers; whether the left antenna's lower synapse count per cell is a
tracing gap or real biology (the female map is balanced, which suggests tracing, UNVERIFIED);
which downstream cells amplify the gap; behaviour with other odors or strengths.

## Review

One independent end-of-task check on the finished result (owner 2026-12-10).

## Result (2026-12-10 18:52; NOT YET independently reviewed)

Frozen verdict: **MIXED / UNRESOLVED.** Mean ± SD over the 6 seeds; spikes over 1.5 s; scorer
`runs/lean-trace/score.py` -> `runs/lean-trace/score.json`. The `on` arm reproduced the D-FLY-11
Stage 1 spike counts exactly (all 18 trials identical). Input check passed in all three arms.

| Arm | Left-odor relay total | Right-odor relay total | lambda |
|---|---:|---:|---:|
| on (mirror) | 34.7 ± 4.9 | 94.2 ± 11.8 | 0.98 ± 0.08 |
| swapL (both antennae = right wiring) | 132.3 ± 8.6 | 126.5 ± 13.7 | -0.05 ± 0.08 |
| swapR (both antennae = left wiring) | 6.3 ± 2.4 | 26.2 ± 6.1 | 1.35 ± 0.42 |

swapL met the receptor-wiring rule (paired drop 1.03 ± 0.09); swapR did not (drop -0.37 ± 0.42,
lambda > 0.4), so neither frozen explanation holds for both arms.

Observation, not a test (rewritten after review AM): with both antennae carrying copies of the right
antenna's receptor cells, the right-odor advantage fell below the preset threshold; with both
carrying copies of the left antenna's cells, the response was small (6.3 and 26.2 spikes) and the
log lean stayed high (1.35 vs 0.98), although the right-minus-left gap in spikes fell from
59.5 ± 8.3 to 19.8 ± 5.7. Where the original lean lives remains unresolved. Active receptor cells
per side (left/right): 1,357/1,343 on, 1,343/1,343 swapL, 883/883 swapR. Totals are spikes above
each seed's no-odor baseline; ± is sample SD over 6 seeds; odor 0.01 on one antenna at a time.
DNa02: in swapR the left DNa02 out-spiked the right in all six seeds under each odor; in no arm did
the DNa02 difference consistently reverse when the odor switched sides.

Scorer notes (review AM; none changes the verdict): the scorer tested |mean lambda| where the plan
says mean |lambda| (0.078 swapL, 1.354 swapR), compared rounded means, and left the on-arm input
check out of the gate (it passed).

What it cannot show (added after review): the swaps change receptor number, type mix, receptor
inputs and per-cell output wiring together, and the mirror rule spreads about half of the direct
receptor-to-relay weight over several counterpart cells. Matching total receptor spikes does not
match input per glomerulus or across arms. So these six seeds cannot split the original lean
between the left cells' tracing, the mirror rule's redistribution, and the relay cells' sensitivity
to weak drive.

Independent check: helper AM (Astra 6.2 high, did not design or run it),
runs/orchestra/r6/answer-AM-leanreview.md. Every number recomputed from the 54 raw trials and
matched; build checked (no output from silenced cells, one copy per source cell, totals preserved);
on arm identical to Stage 1. Wording defects fixed above and in the picture.
