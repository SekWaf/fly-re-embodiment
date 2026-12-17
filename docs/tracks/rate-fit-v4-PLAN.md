# Fitted rate model v4: evened-out brain map; held-still vinegar and smell + wind checks PLAN (2026-12-12)

Owner, 2026-12-12 13:44: "Yes, even out" (D-FLY-14 A). Follows rate-fit-v3-PLAN.md (FAIL 3/5: right arm too weak,
equal smell tipped left). Written before any v4 fit; only equivalence and speed checks of the script run before it.

## Question
With the two halves of the map made alike, (H1) does the fitted brain answer the stronger vinegar side by enough,
and (H2) does smell make it turn into the wind? H2's stimulus (wind) is in no fit of any version.

## The map (src/fly_reembodiment/brain/even_halves.py, wiring "left_orns+even")
Each connection = average of itself and its mirror twin. Cells are paired one to one inside each type by wiring
likeness; cells without a partner (8,508 of 167,174: unequal counts, untyped) get an added twin, and both carry half.
78,862 pairs, 942 unsided cells are their own twin. Total synapses unchanged (121,233,188); 54% of them already had
a matching mirror connection. Connections 24.7M -> 38.3M (imperfect pairs spread out); a Kenyon cell's inputs rise from
171 to 261 connections at lower weight. Verified: the map equals its own mirror image exactly.

## Fit
Same targets, weights, options, learning rate and 600 steps as v3; 5 fits, seeds 30-34. Because the map is its own mirror
image, mirrored conditions are computed once and reflected, and same-on-both-sides conditions run on half the brain:
same numbers, less work (checked against the full run before fitting). One VA7l receptor pair (nerve labels differ between
twins) is left out of the fictive-odor condition so that it mirrors exactly. GPU under half via governor.py.
Held-out checks are run by a separate script only after all five fits are saved.

## H1: vinegar stronger on one antenna (same arms and rule as v3)
Pass per fit: L strong >= +3 Hz and R strong <= -3 Hz (DNa02 left minus right, change from no smell). Overall: >= 4 of 5.
**By construction R strong = -L strong and EQUAL = 0**, so sides agreeing is NOT evidence of anything here; H1 now only
asks whether the response is big enough and toward the stronger side. Both arms are still run (they check the arithmetic).
Reported, not scored: differences of 2, 4, 10, 20, 40% of the mean (mean strength 0.75).

## H2: smell + wind (fly held still)
Arms: smell (none / vinegar 0.75 on both antennae) x wind (off / from left / right / front / rear). Wind sets the rate of
antennal wind cells (zones C and E) with the existing encoder (senses.WindSense, axis 45 deg).
Strength 15 Hz per cell is the scored one; 5 and 40 are reported only. The strength is hand-set, not measured.
Input check: summed wind-cell rate per zone and side. Measure: DNa02 left minus right (positive = toward left).
Pass per fit: wind from left + vinegar >= +3 Hz (turning into the wind), AND at least 1 Hz more than wind from left with no
smell. Overall: >= 4 of 5. Right wind must mirror it (by construction; arithmetic check).
Counts against: turning away from the wind with smell, or no change with smell.
Also reported: the same arms on the v3 brains (map as traced, left and right wind separately). Those differ in map and
seeds, so that comparison is an observation.

## Then
Walking food test only if H1 and H2 both pass; it gets its own plan. One independent review at the end.

## What this cannot show
- Which original lopsidedness caused the v3 lean (the rule changes everything at once).
- That a real fly's halves are averages; the rule replaces traced wiring. Real small asymmetries are erased.
- Wind relay cells are not fitted to any wind recording, so an H2 fail does not show that the wiring cannot do it.
- Timing, spikes, walking, finding food. The 3 Hz and 1 Hz thresholds are our choice.

## Deviation (2026-12-12 21:15, before any held-out result)
Seed 32 was stopped at about step 200 of 600 and restarted from step 0 so that fits can be paused: fit4.py now saves its
full state every 10 steps and resumes from it. Targets, settings, steps and pass rules are unchanged. Seeds 30 and 31 ran
without save points. Log of the stopped run: runs/rate-fit/results_v4/seed32_stopped_at_200.log.
Resume check (seed 32, stopped and resumed at step 10): fit loss identical to the stopped run at step 25 (39.0415), 22.8097 vs
22.8095 at step 50, 8.3872 vs 8.2906 at step 75. The two runs already differed by rounding at step 0, before any resume
(shortcut check 2.7e-5 vs 3.1e-5 Hz), so this looks like graphics-card rounding growing with steps, not the resume; not proven.
