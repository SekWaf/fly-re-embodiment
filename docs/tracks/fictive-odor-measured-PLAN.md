# Plan: one-antenna vinegar with the measured smell input -- real see-saw in DNa02? (written 2026-11-29 03:20, before any run)

Follows runs/fictive-odor/PLAN.md (MET for all Orco receptors at 125 Hz; with only the loop's
6 vinegar glomeruli the far-side drop dominated and the near side barely rose).

## Real fly
Rayshubskiy et al. 2024 Fig 5A (fictive odor, one antenna): near-side DNa02 up, far-side down.
Real vinegar on one antenna makes flies turn toward it (Borst & Heisenberg 1982; Gaudry et al.
2013; behaviour only, DNa02 not recorded with real odor: the comparison is the see-saw sign).

## Model
Same loop brain, open loop, seeds 1000-1003, same timing (1 s settle, 3 x left 0.5 s / 2 s gap /
right 0.5 s / 2 s gap). Smell = the step 4 measured input (scripts/odor_dn_trace.py MEASURED:
measured receptor responses to apple cider vinegar for every receptor type, DoOR, with adaptation,
8 Hz resting rate, measured antennal lobe, gap junctions, receptor factor 1). Odor on one antenna
only, strength 1.0 (the scenes' full odor); the other antenna at resting rate.

## Criterion (judged once, on strength 1.0)
MET if in at least 3 of 4 seeds near-side DNa02 change > +2 Hz AND far-side change < -2 Hz
(change = stimulus 0.5 s minus the 0.5 s before, mean of 6 trials).
Reported, not judged: strength 0.2; DNa01.

## Meaning
MET: the measured smell input gives the real lateral see-saw, a reason to move the food tests to
it (a new pre-registered food test, not this one). NOT MET: the measured input loses the near-side
rise; trace why before changing anything.

## Result (judged once, 2026-11-29 04:46)
MET: 4 of 4 seeds show the see-saw at strength 1.0. Mean: near-side DNa02 +8.7 Hz (seeds +7.0 to
+13.0), far side -25.5 Hz (-22 to -29). Not judged: strength 0.2 gave +7.9 / -27.3 Hz (3 of 4);
DNa01 near +7.1, far +2.0.
Meaning: with measured receptor input for every receptor type, real vinegar on one antenna gives
the real lateral see-saw (with the loop's 6-glomerulus input the near side rose only +1.2 Hz).
The food and wind-tunnel tests still use the 6-glomerulus input; moving them to the measured input
is the next pre-registered test.
