# Signal audit part A: result (2026-12-14 04:30; plan in signal-audit-PLAN.md; not yet independently reviewed)

**Inputs: PASS.** 96/96 walks (a_check.py, formulas rewritten apart from the loop). Smell, wind zones C/E, wind direction and food position match with
no measurable error in any 20 ms window. Odor at the antennae rebuilt from pose matches the delivered one (r >= 0.9998; antenna position was not saved
per window, so that check is approximate). Sides swap between the mirrored headings; blocked smell and blocked wind are flat.
From behind, food smell does arrive: 0.058 in the first 2 s against 0.10 in front. Wind is then carried by zone C alone, about 6 counts left/right.

**"Is it food?"** (a_food.py: steady vinegar .04/.135/.4 against 6 other odors, correlation of evoked patterns.) Taught = T, recordings-only = R.
| Layer | T | R |
|---|---|---|
| receptors | 4/4 | 4/4 |
| first relay | 4/4 | 2/4 (33, 34 narrowly confused with ethyl acetate) |
| lateral horn | 4/4 | 1/4 |
| memory (Kenyon) cells | 3/4 | 0/4 |

**Second fault, in R and in fit5 seed 31 half way.** At vinegar 0.135 about 9% of Kenyon cells answer, in line with the recorded 6 +- 5% (Turner 2008), but
they fire at 200 Hz, the model's ceiling. The fit was given how many cells answer, never how hard they fire. At 0.04 (near the strength met in
the walks) 0-0.6% answer at 1-4 Hz, so this cannot by itself explain the walks; it can colour the held-still tests, which use 0.135.

**Stability** (stable.py, inputs held 3 s). v4 brains keep changing after the 0.4 s the fit saw: 1,600-4,100 cells move by > 5 Hz under vinegar.
fit5 seed 31 at step 270: 402 cells, then steady.

**Relay "32" (replacement seed 132): drifts 78 Hz after the second settling. FAILS.** Brain 32 counts as not repaired, as fixed before that run.

fit5 is not changed while it runs: same script, same 600 steps. A firing-strength target for Kenyon cells would be a new, separately planned fit.

**Real firing strength, read from the paper:** Turner, Bazhenov & Laurent 2008 (J Neurophysiol 99:734-746, results text on Fig. 2E): the most vigorous Kenyon-cell class
fired 4.9 +- 3.0 spikes during an odor response, the other classes fewer. 200 Hz is far above that (about 200 spikes in one second).
