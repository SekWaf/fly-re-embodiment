# Does a foot-on-sugar proboscis extension (stand-in) get more sugar meals while the brain still refuses bitter? (written before the runs, 2026-11-28)

## What and why
runs/feed-proboscis (seeds 740-755) failed its one reach rule: 6 of 16 sugar runs missed the food (5 of 16
before). Reading it afterwards: the proboscis only extends after the brain tasted sugar, so it cannot extend
the reach for the first touch; and in all 6 misses the fly's feet stood on the sugar for about 2.7 s while
the labellum tip stayed 0.16-0.42 mm outside the patch edge. The real fly extends its proboscis when
its legs touch sugar (Thoma et al. 2016 Nat Commun 7:10678, from a search summary: UNVERIFIED in
detail). The brain data have no pathway for that (leg sweet neurons -> proboscis motor neurons = 0 Hz
in runs/leg-taste-screen; the nerve cord is absent), so this is a STAND-IN, labelled as such:
`proboscis_leg_extension = {level = 1.0, hold_s = 0.5}`: while any foot stands in a sugar patch (or
within 0.5 s after the last foot left), the proboscis is commanded to at least `level` (the larger of
that and the brain's own extension). Both numbers hand-made, fixed before running. Bitter and plain food do
not start it. The eat decision stays entirely the brain's (24 proboscis motor neurons, 3 spikes per 0.2 s).

Same scene, brain, leg-sugar brake as runs/feed-proboscis, 16 NEW seeds per condition (760-775):
`sugar`, `bitter_any`, `none_any`. Code: scripts/feed_proboscis_test.py --study leg.

## Pass rules (judged once with `scripts/feed_proboscis_test.py --study leg summary`; same names as before)
R1 sugar: at most 4 of 16 runs without labellum contact (before: 5 of 16 in runs/feed-brake2).
R2 sugar: at least 4 contact runs and eaten in >= 75 % of them.
R3 bitter: at least 3 contact runs and eaten in at most 1.
R4 plain: at least 3 contact runs and eaten in 0.
R5 sugar meals: extension reached >= 0.5 in >= 75 % of the sugar runs that ate.
R6 bitter and plain runs: extension stays below 0.2 in all runs.
Reported, not judged: misses in runs/feed-proboscis (6 of 16) beside this one; the contact time; how many
sugar contacts came with the leg drive already on (the stand-in's share).
A new idea means a new plan on new seeds; these rules are not changed after the result.

## Result (judged once, 2026-11-28 night, `scripts/feed_proboscis_test.py --study leg summary`, seeds 760-775): primary MET (all six rules)
Contact runs (labellum tip in the food) out of 16: sugar 14, bitter 14, plain 14, so 2 sugar runs missed
the food (R1 needed at most 4; runs/feed-proboscis had 6, runs/feed-brake2 had 5). R2: sugar eaten in 12
of 14 contact runs (86 %, needed 75 %), 0.30-0.60 s after the first contact. The 2 contact runs that
were not eaten touched the sugar for only 0.08 s and 0.12 s (the brain needs about 0.25 s, see
runs/feed-timing). R3: bitter eaten in 0 of 14. R4: plain eaten in 0 of 14. R5: the brain's own
extension (the readout, without the stand-in) reached 0.78-0.94 in all 12 meals. R6: extension 0.00 in
every bitter and plain run (the 24 motor neurons did not fire).
Not a rule, for honesty: in 10 of the 14 sugar contacts the leg stand-in was already on at the first
touch, so most of the gain over runs/feed-proboscis comes from the stand-in (a hand-made level of 1.0
and hold of 0.5 s), not from the brain. The brain still decides the meal. Different seeds from
runs/feed-proboscis, so the 6 -> 2 misses is not a paired comparison.
