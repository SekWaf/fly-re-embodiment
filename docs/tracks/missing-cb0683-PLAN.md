# Does the one-sided CB0683 cause the left lean? (MaleCNS), plan

Written 2026-12-05 19:50 PT before any run, under the owner's unbiased-test rules (AGENTS.md).

## Background (checked in the data before writing)
An outside audit (Astra 6.2, high effort; asked by the owner) found that MaleCNS v1.0 has only one
CB0683 cell (left, body 527409, "Prelim Roughly traced"). It receives smell receptor input
(ORN_DP1m 431, ORN_DA1 127 synapses) and makes 99 synapses onto the left LAL011, the cell whose
removal cut the left lean by about 40% (`left-lean-trace-PLAN.md`). FlyWire v783 has CB0683 on both
sides, each onto its own-side LAL011 (112 left, 109 right synapses). So the right CB0683 is most
likely missing from the male map, not missing from the animal (UNVERIFIED: the map alone cannot
prove it).

## Question
If the lone left CB0683 is switched off, so that neither side has it, does the left lean with equal
smell go away, and does the right turn cell start answering right-side smell?

## Arms
Same brain, settings and smell level (0.17) as the still-fly test; seeds 1-16; 2 s; arms none,
left only, right only, both. Two conditions run in the same session: baseline (nothing switched
off) and CB0683 off (the one left cell). One factor: CB0683.

## Pass rules, fixed now
1. Lean removed: the lean (left DNa02 minus right DNa02, "both" minus "none") falls by at least
   half, the fall exceeds 2 Welch standard errors, and total DNa02 firing in "both" stays at least
   30% of baseline (if it falls below, report "removed the response, not the lean").
2. Mirror: in the CB0683-off condition, the left-only response of the left DNa02 and the
   right-only response of the right DNa02 (each minus "none") differ by less than half of their
   baseline difference.
3. Smell arrives: DM1/VA2 relay firing within 20% of baseline in every arm.
Against: rule 1 fails; then CB0683 is at most a partial contributor.

## What it cannot show
Switching off the left cell is a symmetry test, not the real fix: a real fly has CB0683 on both
sides, so the faithful model would add a mirrored right CB0683 (the owner's mirror rule, D-FLY-1,
was approved for mouth cells). The audit's second lead (left DM4 inhibitory relay with 1 receptor
synapse vs 64 on the right) is not tested here. Held-still fly, constant smell.

## Result (20:10 PT; `scripts/cb0683_score.py`, reproduced by the independent reviewer)
Picture: `docs/results/2026-12-05-missing-cb0683.png`. Replicate checks identical.

| | Baseline | CB0683 off |
|---|---|---|
| Lean (equal smell) | 5.00 | 1.44 (fall 3.56, Welch SE 0.74) |
| DNa02 left / right, equal smell | 5.19 / 0.19 | 1.81 / 0.44 |
| Left-only: left DNa02 response | 5.19 | 0.25 |
| Right-only: right DNa02 response | 0.44 | 0.63 |
| Relay firing ratio | - | 0.99-1.01 |

All three rules pass, with these limits from the review:
- The right DNa02 sits at its floor, so "lean removed" and "left response removed" cannot be
  separated: switching off CB0683 removes most of the left turn cell's smell response, and with it
  about 70% of the lean (3.56 of 5.0, SE 0.74).
- Rule 2 passes trivially: the right turn cell never answered right-side smell (0.44 before,
  0.63 after). Without CB0683 both turn cells are near floor, not a mirrored working circuit.
- CB0683 removal (71%) beats LAL011 removal (44%), so it acts through more than LAL011.
- The remaining lean (1.8 vs 0.4) is small and untested against zero. No same-session matched
  control. That the right CB0683 is missing from the male map is UNVERIFIED.
- The faithful test is adding a mirrored right CB0683; this test only shows the cell matters.
