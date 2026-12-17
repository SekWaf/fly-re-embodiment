# Where do left and right first stop matching? (MaleCNS, mirrored CB0683), plan

Written 2026-12-06 02:10 PT before any run (AGENTS.md "Unbiased tests").

## Question
With the mirrored right CB0683, left-only smell drives the left DNa02 about twice as hard as
right-only smell drives the right DNa02 (5.6 vs 2.8), and equal smell drives only the left.
Along the path from the smell relays to DNa02, at which cell types does the response on the
stimulated side to one-sided smell stop matching its mirror twin's response to the mirrored smell?

## Run (observation; ranks candidates only)
Mirrored model (defaults), level 0.17, seeds 1-16, 2 s, arms none/left/right/both, every cell's
spike count saved.

## Measure, fixed now
For each cell type with cells on both sides (excluding DNa01/DNa02):
ipsi_L = left cells' firing in left-only minus none; ipsi_R = right cells' firing in right-only
minus none; contra_L = left cells in right-only minus none; contra_R = right cells in left-only
minus none (sums over the type's cells on that side, mean over seeds; per-cell means reported
for unequal cell counts). Mismatch reported as two parts: ipsi_L - ipsi_R and contra_R - contra_L
(positive = left stronger). A type is flagged if a part exceeds 3 SE (paired over seeds) and the larger
response is at least 5 spikes. Flagged types are ranked by their lean push (as in
`left-lean-trace-PLAN.md`, Amendment 2: evoked firing x signed drive onto left minus right DNa02)
and listed with wiring completeness (input synapses left vs right).

## What it cannot show
Ranking only; a cause needs a switch-off or mirror test with its own plan. Held-still fly,
constant smell.

## Result (07:15 PT, `scripts/mirror_match.py`, observation: ranks candidates only)
Recording replicated exactly; DNa02 left/right by arm matched the earlier mirrored run (none
0.12/0.56, left 5.75/0.00, right 0.00/3.38, both 5.31/0.25). 11,280 two-sided types, 458 flagged.
Deviation: the per-cell means named in the plan are not printed separately (all top types have
equal cell counts on both sides, so sums equal per-cell x n).

The largest flagged mismatch in favour of the left is the mirrored cell itself: CB0683 fires 70.5
spikes (left cell, left-only smell) vs 34.2 (mirrored right cell, right-only smell), z 27.9, with
mirrored wiring (same totals; synapses split evenly over counterpart cells). Types it connects to
also answer more on the left (association, not shown to be caused by it): LAL011 9.4 vs 3.1,
DNa11 5.5 vs 0.6, DNg75 6.8 vs 0.9, DNa06 11.2 vs 2.0. Upstream, the receptors (883 left vs 1343
right cells) and DM1/VA2 relays already differ, in the opposite direction (right stronger). Some types answer more strongly on the right
(SIP022 19.6 vs 32.0, AOTU019 16.7 vs 29.6, CB0356 2.7 vs 11.8). The smell relays themselves
answer more on the right (DM1/VA2 relays 218 left-only-left vs 325 right-only-right, seed 16).

Since CB0683's wiring totals are mirrored, the difference is consistent with its senders firing
differently (per-cell splits and partner cell counts could also contribute).
Note: in `mirror_match.py` the lean-drive weights and input counts come from the published wiring
file, which lacks the mirrored cell, so CB0683's push and in_R (0) are understated / not
comparable; spike counts are unaffected.
Follow-up (post-hoc, observation): split CB0683's evoked input by sender type
(`scripts/cb0683_inputs.py`).

Follow-up result (post-hoc observation, `cb0683_inputs.py`, `dp1m_check.py`, `dp1m_inputs.py`):
CB0683's largest input difference is from DP1m smell receptors (431 synapses; evoked input
12,944 left vs 7,875 right). Right DP1m receptors fire less than left (evoked 18.8 vs 31.7 per
cell, rest 1.2 vs 4.3); DM1, VA2, DM4 receptors match. Male map: 17 left / 14 right DP1m receptor
cells (female FlyWire 16 / 16); each right cell receives about 28% more inhibitory local-cell
synapses. Independent review (rule 9) checked these numbers and corrected the wording above.
