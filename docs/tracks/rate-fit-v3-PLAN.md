# Fitted rate model v3: smell-to-turn-cell link fitted; held-out vinegar side check PLAN (2026-12-11)

Owner, 2026-12-11 20:50: "A: fit that link" (D-FLY-13): fit the link to Rayshubskiy 2025 too; the proof moves to
checks the fit never sees. Follows rate-fit-PLAN.md (v1) and rate-fit-v2-PLAN.md (v2), both FAIL.
Written before the 5 v3 fits. One smoke fit (seed 98, 150 steps) was run to check the script; only its fit
numbers were read, and its file is deleted unread for the held-out part.

## Question
Fitted on recordings that now include the fictive-odor turn-cell responses, does the brain generalise to a
stimulus it never saw: real vinegar on both antennae, stronger on one side? Real flies turn toward the antenna
that gets more odor (Gaudry et al. 2013, walking flies; Borst & Heisenberg 1982 and Duistermars et al. 2009,
UNVERIFIED here), and DNa02 drives turning to its own side (Rayshubskiy 2025).

## Model and fit (changes from v2 only)
- Same model options as v2 (norm_in, pre_gain, global strength fixed at 1, rollback, gradient clip, leak 0.1).
- New fit conditions: antennal ORNs only (entry nerve AN; palp ORNs excluded, review V) on ONE antenna
  +30 Hz above spontaneous. Targets, Rayshubskiy 2025 (immobile, Fig. 6C-D): DNa02 same side +14 (tolerance 5),
  other side +3 (tolerance 4); DNa01 (Fig. 5 supp. 2): same side +5, other side -5 (tolerance 5).
  The 30 Hz fictive strength is a chosen value (real light-driven ORN rate unknown).
- Antennal-lobe (Olsen) loss weighted 3x; Adam step 0.02 (v2: 0.05). Reason: v2 lost the antennal-lobe fit.
- All v2 targets kept (Olsen, Gaudry, PN/LN rest, Frechter lateral horn, Vrontou MBONs, Kenyon cells,
  DNa02 rest 19 Hz from Yang 2024).
- 5 fits, seeds 20-24, 600 steps each. Final parameters = best fit loss seen.

## Held-out check H1 (fit never sees vinegar or two-sided unequal odor)
Vinegar = the measured ACV pattern the walking fly uses (configs/circuits/orn_responses_acv_v783.json via
orn.type_responses), on all sided ORNs, scaled per antenna. Arms (fly held still, 0.4 s, mean of last 0.1 s):
NONE; L strong (left 1.0, right 0.5); R strong (left 0.5, right 1.0); EQUAL (0.75, 0.75); L only; R only.
Input check: per-side summed ORN rate in each arm.
Measure: DNa02 left minus right, each as change from NONE.
Pass per fit: L strong >= +3 Hz and R strong <= -3 Hz. Overall PASS: at least 4 of 5 fits.
Reported, not scored: EQUAL (expect near 0), L only / R only, DNa01, fit quality per target.
Counts against: no sign flip between L strong and R strong, or EQUAL as large as the strong arms.

## Later held-out checks (separate plans, not run here)
- Smell plus wind turning upwind: needs wind input on both antennae; the male map's right antenna wind
  cells are missing (D-FLY-6 still open), so this waits on the owner.
- Walking food test with this brain driving the fly.

## What this cannot show
- The fictive-odor side response is now fitted, so it is no longer evidence; only H1 is.
- H1 is a cousin of the fitted stimulus (one side stronger, both sides on); passing shows generalisation from
  one-sided to two-sided unequal input, not walking or food finding.
- Timing, spikes, uniqueness of the fitted numbers, real concentrations (DoOR is high concentration).
- The 3 Hz threshold is our choice; the real DNa02 difference for a 2:1 vinegar ratio is not measured.

## Result (2026-12-12 05:54; reviewed by W, corrections applied)
Seeds 20-23 ran 12-11 (fit3.py). Seed 24 was cut off by the PC restart and rerun from scratch on 12-12 with
fit3_capped.py: same objective and gradient maths, conditions run in chunks of 12 with rests so the job stays under half the
graphics card (owner rule 12-12). Iteration 0 loss 286.1501 in both versions, but the numerical paths then part
(iteration 75: 7.13 full, 8.18 capped). Deviation: execution only; FAIL holds whether seed 24 passes or not. Seeds
20-23 were read before seed 24 finished; nothing in the plan, fit or rule was changed.

**H1: FAIL. 3 of 5 fits pass (4 needed).** DNa02 left minus right, change from no smell, Hz:

| fit (seed) | L strong | R strong | EQUAL | L only | R only | pass |
|---|---:|---:|---:|---:|---:|---|
| 20 | +6.09 | -3.85 | +1.10 | +10.51 | -8.69 | yes |
| 21 | +6.62 | -4.01 | +1.21 | +11.32 | -9.18 | yes |
| 22 | +7.34 | -2.23 | +2.51 | +11.38 | -7.29 | no (right arm) |
| 23 | +6.98 | -2.30 | +2.31 | +10.56 | -7.07 | no (right arm) |
| 24 | +6.38 | -4.12 | +1.16 | +10.98 | -9.39 | yes |
| mean +- SD | 6.68 +- 0.49 | -3.30 +- 0.95 | 1.66 +- 0.69 | 10.95 +- 0.41 | -8.32 +- 1.08 | 3/5 |

- The sign flips with the stronger side in 5/5 fits; the left arm passes 5/5, the right arm 3/5.
- EQUAL is not zero: equal vinegar raises the left turn cell more than the right, compared with no smell, in 5/5 fits.
  In seeds 22 and 23 this exceeds the size of the R strong response, the pattern the plan listed as counting against.
  Cause not traced. Hypothesis (W): left/right receptor counts 1,357/1,343 after mirroring, plus unequal downstream wiring.
- Per cell, mean +- SD over 5 fits, change from no smell: DNa02 left/right L strong +16.02 +- 0.32 / +9.34 +- 0.73,
  R strong +10.81 +- 0.34 / +14.11 +- 1.15, EQUAL +13.35 +- 0.31 / +11.69 +- 0.93. DNa01 left/right L strong
  +2.41 +- 0.24 / -1.47 +- 0.69, R strong -1.27 +- 0.33 / +1.96 +- 0.76, EQUAL +0.42 +- 0.27 / +0.62 +- 0.73.
- Input check: summed ORN rate L strong 72,098 / 40,606; R strong 41,293 / 70,853; EQUAL 56,695 / 55,729 (left 1.7% higher).
- Fit quality: fictive-odor DNa02 same side 13.6-14.7 (target 14), other side 2.7-3.8 (3); DNa01 within 0.6 of +-5;
  DNa02 rest 18.3-19.5 (19). The antennal-lobe fit stays poor: relay cells at 30 Hz input reach 7-59 Hz against
  recorded 51-134; one-antenna ratio 1.28-1.51 against 1.47-1.86.

### Observation, not a test: smaller left/right differences (h1_sweep.py, added after reading seeds 20-23)
Same brains, mean strength 0.75, d = (left - right) / mean. DNa02 left minus right, Hz:

| d | -67% | -40% | -20% | -10% | 0 | +10% | +20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| range over 5 fits | -4.12 to -2.23 | -2.02 to -0.33 | -0.43 to +1.09 | +0.36 to +1.80 | +1.10 to +2.51 | +1.84 to +3.22 | +2.59 to +3.93 |

With 10% more smell on the right, all five brains still lean left. In the 8 lateral right-copied walking runs the
difference from each antenna's 8 s mean was 0.29-3.93%, always left-higher wherever the food was; single 20 ms moments
were larger than 26% in 1,438 of 3,200 windows (maximum 82.5%). The v2 brains stay within 0.123 Hz of zero at every d;
v2 and v3 also differ in seeds, steps, learning rate and loss weights, so this does not isolate the fitted link.

### What this does not show
The limits listed above stand. The vinegar mixture was held out, but ethyl acetate, one of its components, was in the fit. The fitted one-sided response is an input to this check, so this is generalisation to
a related stimulus, not independent proof that the wiring steers. Nothing here tests walking, wind or food finding.
