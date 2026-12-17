# Advisor brief 2 (Fable 5.2 high, via the owner's API) - 2026-12-08 01:05 PT

You are the ADVISOR for a hard research problem; read-only (do not edit files, do not start simulations). Project
folder is the current directory. Read first: AGENTS.md ("Unbiased tests"), .agent/DECISIONS.md (card D-FLY-5 and the
Locked section), docs/tracks/dna02-measured-rates.md, docs/tracks/lateral-signal-trace.md (smell and wind sections),
docs/tracks/walkmode-wind-PLAN.md (plan + Result), docs/tracks/female-lean-trace.md.

Goal: a whole-brain connectome LIF fly (MaleCNS v1.0) that, hungry, finds food by smell and eats it; success = senses
in as in a real fly, the brain's own descending cells order the legs; no made-up pushes; owner-approved stand-ins only;
real-chemical activity allowed when sized from measurements. Completion bar: frozen 30 s cohort on held-out seeds
24100-24111, both servings eaten in >=9/12, p<0.05 vs odour-blind and vs no-yaw controls.

New result tonight (independent review pending): held still, with DNa02 lifted to its measured walking rate (~20 Hz,
Poisson background 177 Hz x 2 mV, equal both sides) and wind at 15 Hz per JO cell, the decoded turn goes TOWARD the
wind: +8.5 deg/s (SD 5.2, 8/8 seeds) without smell, +7.2 (SD 5.7, 7/8) with smell 0.044; without walking mode +1.0 /
+1.9. It failed the pre-registered 20 deg/s bar and the improvement-over-off criterion (+5.3, SD 7.1). Smell does
not gate it. The owner has not answered D-FLY-5 (walking mode, wind, walking speed); the owner is away until the
afternoon and must not be asked anything before then.

Questions (concise, under ~900 words, evidence with file:line or citations, mark guesses):
1. Is +7-8 deg/s upwind with walking mode a real effect worth building on? What limits it (decoder gain DNA02_GAIN 4
   deg/s per Hz in src/fly_reembodiment/motor.py; DNa01 silent; JO gain; DNa02 rate)? Which single next held-still test
   most cheaply tells whether a measured setting (e.g. wind gain 40 Hz from the approved sweep, or DNa01 also lifted to
   its measured walking rate) raises it toward real upwind turning rates? Give the real fly's upwind turning rate during
   odour with a citation.
2. Real flies turn upwind with smell and not (or downwind) without. In this model smell does not gate it. Which real
   pathway would provide smell gating (e.g. LH -> FB, Matheson 2022; MBON/LH to LAL), and can the saved counts in
   runs/walkmode/w1,w2 (all_counts.npz, rows with drive/odor/wind) show whether smell changes activity anywhere on the
   wind-to-turn path? Suggest the analysis precisely.
3. Is a closed-loop walking pilot (walking mode on, wind 15 Hz, plume 150 mm/s, balanced food layouts, 8 s) worth
   running tonight as an exploratory observation for the owner's decision, given walking speed is still 0.5-1 mm/s? If
   yes, specify layouts, seeds, measures; if no, what instead.
4. Anything in tonight's work you think is wrong.
