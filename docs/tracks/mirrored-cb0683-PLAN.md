# Mirrored right CB0683 (MaleCNS), plan

Written 2026-12-06 00:25 PT before any run, under the owner's unbiased-test rules (AGENTS.md).
Owner approved adding the cell ("Yes, mirror it", 2026-12-06; DECISIONS Locked).

## Change
MaleCNS v1.0 has CB0683 only on the left (body 527409). A new right cell (id 9000527409) gets the
left cell's connections mirrored: every input from cell p becomes input from p's contralateral
counterpart(s), and every output to cell q becomes output to q's counterpart(s), the synapse count
split evenly when there are several. Counterparts: same `group` on the other side; for cells
without a group (e.g. smell receptors), same type on the other side; unpaired or midline cells
map to themselves. Sign and transmitter as the left cell. Setting `malecns_mirror_missing`.

## Checks before the brain test (unit tests, no brain run)
- The new cell's total input and output synapses equal the left cell's (within rounding).
- Its receptor inputs come from right-side receptor cells; its LAL011 output goes to the right
  LAL011.

## Question
With the mirrored right CB0683 added, does the right turn cell answer right-side smell the way
the left turn cell answers left-side smell, and does equal smell stop leaning left?

## Arms
Still-fly test, same brain and settings as before, smell level 0.17, seeds 1-16, 2 s, arms none,
left only, right only, both. Conditions in the same session: baseline (published map) and
mirrored (right CB0683 added). One factor: the mirrored cell.

## Pass rules, fixed now
1. Input arrives: DM1/VA2 relay firing within 20% of baseline in every arm.
2. Mirror: in the mirrored condition, the right-only response of the right DNa02 (minus "none")
   is at least half the left-only response of the left DNa02, and above 2 SE of zero.
3. No left lean: with equal smell, |left DNa02 - right DNa02| ("both" minus "none") is under
   2 Welch SE of zero, or under one third of the baseline lean.
4. Unchanged elsewhere: the left-only left DNa02 response stays within 30% of baseline.
Against: rule 2 fails (the right cell still does not answer right smell).

## What it cannot show
Whether the real right CB0683 has exactly these connections (mirrored, not traced); other
one-sided gaps (e.g. the left DM4 inhibitory relay) are untouched; held-still fly, constant smell;
whether the fly then turns toward food while walking (a later walking test).

## Result (01:20 PT, `scripts/mirrored_cb0683_score.py`)
The new right cell (9000527409) has the left cell's 2,603 input and 3,629 output synapses.

| DNa02 left / right (spikes in 2 s) | none | left only | right only | both |
|---|---|---|---|---|
| Published map | 0.31 / 0.31 | 5.50 / 0.06 | 0.19 / 0.75 | 5.19 / 0.19 |
| Mirrored right CB0683 | 0.12 / 0.56 | 5.75 / 0.00 | 0.00 / 3.38 | 5.31 / 0.25 |

Rules: 1 input arrives PASS (relays within 0.4%); 2 mirror PASS (right-only right response 2.81,
SE 0.41, vs left-only left 5.63); 3 no left lean FAIL (lean 5.50, SE 0.53, baseline 5.00);
4 left unchanged PASS. So the right turn cell now answers right-side smell (at about half the
left's strength), but with equal smell on both antennae the left turn cell still wins.

Independent review (rule 9) corrections: rule 1 is now scored per side (deviation: the plan said
"relay firing"; all eight arm-side relay counts are within 1% of baseline). Rule 3 used a
per-seed SE, not Welch (deviation; verdict unchanged at lean 5.5, SE 0.53). "About half" means a
right/left ratio of about 0.4-0.65 at 1 SE; the no-smell arm also shifted (right 0.31 -> 0.56),
within run-to-run reshuffling. Why the right turn cell falls silent under equal smell (0.25,
below its no-smell 0.56) is unexplained. The mirrored cell's 2,603 input and 3,629 output synapses
land on the right-side counterparts (e.g. 99 onto the right LAL011); 17 synapses from partners
without a counterpart stay unmirrored.
