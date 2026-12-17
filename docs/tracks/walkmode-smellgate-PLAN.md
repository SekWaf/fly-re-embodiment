# Does the brain's wind turn depend on food smell? Held still, walking mode on (PLAN)

Registered 2026-12-08 09:26 PT (commit 903b127; earlier draft of this line said 10:40, a clock slip), before any scored trial (0.2 s smoke on seed 145 is engineering; its smell arm
reproduced walkmode-groups' smoke exactly). Owner away; D-FLY-5 (walking mode) unanswered: stays OFF by default.
Exploratory. Prompted by advisor 5 (runs/orchestra/fable-answer-5.md, section 2: "Not tested: smell gating").
Runner scripts/walkmode_smellgate_run.py; scorer scripts/walkmode_smellgate_score.py (committed with this plan, dry-run).

## Why
Real hungry flies turn upwind mainly when they smell an attractive odour, and drift slightly downwind without it
(Alvarez-Salvado et al. 2018; Steck et al. 2012 - UNVERIFIED, from the advisor's memory; papers not read tonight).
Every walking-mode wind test so far had food smell on. Without a no-smell arm, the model's wind turn could be a plain
wind reflex rather than smell-driven upwind steering. This test measures that; it does not change the model.

## Fixed settings
Identical to walkmode-groups (male map defaults, 24 h hunger, measured resting smell-cell firing 8 Hz, measured decoder,
walking mode 177 Hz x 2 mV on both DNa02, wind gain 15 with the left antenna scaled C x 22/46, E x 110/157, 4 s, seeds
145-156). Arms with smell 0.044 must reproduce walkmode-groups' off, E_left, matched_left and matched_right yaw exactly.

## Arms per seed (8) = smell {0.044, none} x wind {off, E_left only, wind from the left (C_left + E_right), wind from
the right (C_right + E_left)}. "None" = odour concentration 0; resting smell-cell firing stays (measured, on by
default). 96 trials, 2 workers; one repeat per worker must be identical (repeat is a no-smell arm; the smell arms' determinism
rests on the walkmode-groups repeat and the exact-reproduction check). The scorer's --no-repro flag is for dry runs
only and never produces the result. One factor per comparison: smell, with each
wind arm measured against its own smell condition's wind-off arm.

## Measures
shift(w, s) = yaw(w|s) - yaw(off|s) (deg/s, + = left). Smell effect G(w) = shift(w, smell) - shift(w, nosmell) per seed.
Also DNa02 L/R Hz per arm; smell-cell spikes. "Beyond SD" = |mean| > SD of the 12 per-seed values; directional claims
need >= 9/12 same sign.

## Input checks
(a) Smell cells (types starting "ORN_", left or right side only, as the smell sense drives them) fire more with smell than without, in every wind condition (summed spikes,
mean difference > SD). (b) Driven wind groups' spikes per cell exceed wind off (mean > SD) in both smell conditions.
(c) off DNa02 L and R each >= 10 Hz (means) in both smell conditions. (d) Reproduction of walkmode-groups (above).
(e) Repeats identical; seeds 145-156, 8 arms each. Any failure: every prediction "not readable". Arms with DNa02 mean
< 5 Hz on either side: "floor-limited", not scored.

## Predictions (real-fly expectation: smell makes the upwind turn larger)
P1 (E_left, the only wind group that steered so far): G(E_left) < 0 beyond SD with >= 9/12 ("smell-gated: smell makes
the rightward wind turn larger"). Counts against: |mean G| within SD ("no detectable smell gating") or G > 0 beyond SD
with >= 9/12 ("smell reduces the wind turn").
P2 (wind from the right, C_right + E_left): same rule on G(matched_right).
Specificity check (review): if G(wind from the left) is beyond SD with the same sign as G(E_left), any "holds" becomes
"general smell effect on yaw, not wind gating" (that wind arm does not steer, so a smell effect there is not gating).
A "holds" is worded "left-antenna E path only; mirror not testable".
Power (review): G is a difference of two shifts (each SD about 12-18 deg/s), so its SD is about 17-25; "beyond SD"
needs a mean G of roughly 20 deg/s or more. A within-SD "counts against" is therefore weakly informative. Seed pairing
between arms is nominal (paths diverge from the first step). SE is reported beside SD.
Descriptive: shift(E_left, nosmell) on its own (does the brain turn with wind and no smell?).
Mirror (rule 2): wind from the left is included, but walkmode-groups found it does not steer (-3.1, SD 10.6), so it
cannot show gating on the other side; its G is used only for the specificity check above.

## Cannot show
Gating in a walking fly or in a plume; other smell levels (only 0.044 vs none); other odours; whether the real fly's
gating runs through the same cells; the right antenna's side (male map one-sided, see walkmode-groups / mirror-loop-trace);
a within-SD G is no detectable effect, not proof of none (effects under ~20 deg/s undetectable with this spread);
whether smell gates wind through the right antenna (rule 2 cannot be met: the mirror wind group does not steer).

## Plan review (2026-12-08 09:27 PT, independent agent, before any scored trial)
Fix first; applied: "holds" worded as left-antenna path only (rule 2 not testable); specificity check on wind from the
left made a named rule; smell-cell input check restricted to left/right cells (409 unsided ORN cells are never driven);
power statement corrected (G SD ~17-25, need ~20 deg/s), SE added; repeat and --no-repro notes. Reviewer confirmed that
odour 0 leaves resting smell-cell firing at 8 Hz on the same cells (src/fly_reembodiment/orn.py), the smell arms are the
walkmode-groups calls, ORN_ selects smell cells, wind spike keys exist, signs and gate() match the plan.

## Result (2026-12-08 10:24 PT; independent review: numbers and labels stand, re-score identical, wording corrected)
runs/walkmode-smellgate/score.json. Readable: all input checks pass (smell cells fire 126.6k vs 70.2k spikes with vs
without odour in every wind arm; wind groups driven; wind-off DNa02 >= 10 Hz in both smell conditions: smell L 18.7,
R 16.4; no smell L 18.7, R 20.5); smell arms reproduce walkmode-groups exactly; repeats identical; no arm floor-limited.
- P1 (E_left): "counts against: no detectable smell gating". Shift with smell -24.6 (SD 18.1), without -10.8 (SD
  15.0); G = -13.8 (SD 15.3, SE 4.4), 10/12 seeds negative, within SD. Under this plan's power note a within-SD result
  is weakly informative (effects under ~20 deg/s undetectable): direction as predicted, 10/12 seeds, but |G| < SD;
  the registered label reflects the magnitude rule, and the test is underpowered.
- P2 (wind from the right, C_right + E_left): G = -19.1 (SD 14.8, SE 4.3), 12/12 negative, which would meet the
  "holds" rule, but the specificity check fires: G for wind from the left (which does not steer) is -11.5 (SD 11.3,
  SE 3.3), 10/12 negative, beyond SD with the same sign. Registered label: "general smell effect on yaw, not wind
  gating" (specificity trigger is marginal: 11.5 against SD 11.3).
- Descriptive: without smell, wind from the left shifts yaw +8.4 (SD 12.8, 9/12 left) and wind from the right -6.3
  (SD 10.1, 9/12 right), both within SD; with smell -3.1 and -25.4.
Wind-off yaw with smell minus no smell: +15.5 deg/s (SD 6.7, 12/12 left; observation). With wind on, absolute yaw
differs by G + 15.5: E_left +1.7, wind from the left +4.0, wind from the right -3.6 (all within SD).
Observation, not a test: in this model, held still, smell moves the no-wind yaw about 15 deg/s left, and yaw under each
wind arm barely changes with smell. G is negative mainly because the wind-off reference moved. Wind turns measured
against each smell condition's own wind-off arm are therefore not a clean gating measure here. Most of G likely reflects
the changed wind-off baseline (right DNa02 20.5 -> 16.4 Hz); a smell x wind interaction cannot be separated by this
design. The test does not show the real-fly pattern in which smell specifically enables an upwind turn.
Cannot show (review): gating separated from a smell-induced baseline shift (the reference is the same-smell wind-off
arm); absolute upwind steering against an unchanged baseline; why right DNa02 drops with smell; free walking, other
concentrations, the mirror side; G > 0 threshold untested (power ~20 deg/s); seed pairing nominal; held-out seeds not
used; n = 12, one brain map.
