# Single wind-cell groups, held still, walking mode on (PLAN)

Registered 2026-12-08 02:55 PT, before any scored trial (0.2 s smokes on seed 145 are engineering; the first smoke
showed a runner bug, groups overwritten when merging wind calls, fixed before this plan).
Owner away; D-FLY-5 not answered: walking mode and any antenna evening-out stay OFF in the model default. Exploratory.
Design from advisor 3 (Fable 5.2 high via the owner's API, runs/orchestra/fable-answer-3.md).
Runner scripts/walkmode_groups_run.py; scorer scripts/walkmode_groups_score.py (committed with this plan).

## Why
docs/tracks/walkmode-gain-PLAN.md: with the left antenna's wind input matched to the right's, right wind shifts the
held-still turn by -31 deg/s from wind off (0/8 seeds positive) but left wind by only -3 (SD 15). Steering
toward the wind would therefore work from one side only. Which wind-cell group carries the turn, and does the right
antenna mirror the left at equal summed input? Also: the "cell count" reading could instead be a threshold in total
drive; single groups at equal totals test mirror symmetry directly.

## Fixed settings
As docs/tracks/walkmode-gain-PLAN.md: male map current defaults, 24 h hunger, measured ORN 8 Hz resting, measured
decoder (gain 4), walking mode ON 177 Hz x 2 mV on both DNa02, smell 0.044 both antennae, 4 s, 20 ms steps, from rest.
Wind gain 15 Hz per JO cell (owner-approved value); per active cell 15/sqrt(2) as the 45 deg encoder gives.
Left-antenna groups scaled to the right antenna's cell count (C_left x 22/46, E_left x 110/157) in every arm, so mirror
pairs get equal summed input (E 1167 Hz, C 233 Hz). JO cell types (male map): all E cells are wind/gravity subtypes
(EV1-6, ED1-2); no JO-F (avoidance) cells are driven. Seeds 145-156 (n = 12; new development seeds; held-out
24100-24111 untouched). 96 trials, 2 workers; one repeat per worker must be identical.

## Arms per seed (8)
off; E_left only; E_right only; C_left only; C_right only; matched left (C_left + E_right); matched right
(C_right + E_left); matched front (E_left + E_right).
Each comparison is one arm vs wind off (one factor: which group is driven). Mirror pairs: E_left vs E_right,
C_left vs C_right, matched left vs matched right.

## Measures
Per seed: shift = yaw(arm) - yaw(off), deg/s, + = left; DNa02 left and right Hz and their shifts; brake = 1 -
(DNa02 L+R)(arm)/(L+R)(off); MDN and DNpe023 spikes per side (all-cell counts). Mirror sum S_E = shift(E_left) +
shift(E_right) (0 if the two antennae mirror), likewise S_C. H = (yaw(matched left) - yaw(matched right)) / 2.
Pairing by seed is nominal (arms diverge from step one); "beyond SD" = |mean| > SD of the 12 per-seed values;
directional claims also need the same sign in >= 9 of 12 seeds.

## Input checks (rule 4)
(a) In each arm, the driven groups' spikes per cell exceed wind off (mean > SD); undriven groups stay within wind
off + its SD (mean of differences <= SD). (b) Wind off: DNa02 L and R each 15-25 Hz, |L-R| < 5 Hz. If (a) or (b)
fails: "not readable". (c) Reported, not gating: arms where either DNa02 averages < 5 Hz are "floor-limited" and their
predictions are not scored.

## Predictions (advisor 3), each beyond SD and >= 9/12 seeds
P1: E_left only shifts yaw rightward (< 0), with |mean| >= 0.5 x |mean shift of matched right|.
P2: E_right only gives no leftward shift (|mean| <= SD). Counts against P2: > 0 beyond SD, >= 9/12.
P3: C_left only and C_right only each within SD.
P4: matched front shifts rightward (< 0).
P5: H > 0 beyond SD, >= 9/12, and mean H < 20 (replication of the gain test's matched H 14.2).
Mirror question (descriptive, same rule): "uninformative" unless E_left or E_right shift is beyond SD with >= 9/12
same sign; then S_E beyond SD (>= 9/12 same sign) = the E groups do not mirror, else they mirror at equal input. The
signs of both shifts are reported (both rightward = neither mirroring nor one-sided).
Counts against the "one-sided right-antenna E path" idea (advisor): P2 counts-against or "E groups mirror".
"Within SD" (P2, P3) is a null result, not evidence of equivalence; means and SDs are reported beside every verdict.
P1's 0.5 x matched-right comparison is unpaired and mean-only (descriptive part of P1).
If any input check fails, every prediction is "not readable". The scorer asserts seeds 145-156, 8 arms per seed,
equal manifest and weights across workers, and the planned input totals.

## Cannot show
Which downstream step is missing on the right; anything in a walking fly; whether real JO-E cells fire this much in
150 mm/s air; other gains, smell levels, rear wind; effects of per-cell wiring separate from rates: mirror pairs match summed input but differ in cell count and
per-cell rate (E_left x 0.70), so a mirror failure cannot separate rate from wiring or cell count. DNa02 is one cell
per side in the male map.

## Plan review (2026-12-08 03:05 PT, independent agent, before any scored trial)
OK after fixes; runner verified (arms, scaled inputs, merge by max, seeds, replicate, no leakage). Applied: "not
readable" overrides predictions; mirror verdict needs a real E effect first ("uninformative" otherwise) with sign
count and both signs reported; scorer asserts seeds/arms/workers/input totals; scorer dry-run on synthetic data;
committed before the scored run; null-result and rate-vs-wiring caveats added.

## Result (2026-12-08 03:35 PT; independent review 03:45: verdicts stand, re-score byte-identical, wording corrected)
runs/walkmode-groups/score.json. All input checks pass; repeats identical; no arm floor-limited; no deviations.
Predictions P1-P5 all "holds"; E mirror "do not mirror"; one-sided E path idea "not contradicted".
At equal summed input (E 1167 Hz), driving only the left antenna's E wind cells shifted the held-still turn by -24.6
deg/s (SD 18.1, 11/12 seeds negative), to the right, by lowering the left DNa02 from 18.7 to 10.0 Hz. The right
antenna's E cells shifted it by -1.4 (SD 10.2), within noise (a null result, not equivalence). C cells alone: -2.0 and
+0.9 (SD 12.3). Matched front -23.5 (SD 13.8, 11/12). With the encoder's current mapping, wind from the right drives
the left antenna's E cells, so the model steers toward right-side wind but not toward left-side wind. S_E -26.0 (SD
24.9, 10/12 same sign): a thin margin; the verdict rests more on the two arms read separately. The pair differs in
cell count (157 vs 110) and per-cell rate (x0.70), and the right antenna's sensory fibres are known to be incompletely
traced, so the data do not say whether wiring, cell count or per-cell rate causes it. Matched arms replicate the gain
test (H 11.1, SD 6.9, 11/12 positive; below 20). MDN and DNpe023 rose in every wind arm, C and E_right included.
Supporting wiring fact (runs/map-root/fragments.json, audit of 2026-12-07): right antenna JO outgoing contacts 171,888
vs left 472,530; E per cell 1,153 vs 1,759; the right side's 95 "JO-unclear" cells (92 labelled wind/gravity) are
mostly empty fragments (median 0 outgoing contacts, 49 with no partners), so they cannot complete it.
Cannot show (review): wiring vs count vs rate; true right-side wiring gap vs incomplete tracing; side mapping of the
encoder unverified; held still, one gain, one smell level, 4 s; nothing about a walking fly; real JO-E rates in 150
mm/s air unverified (Yorozu 2009 / Suver 2019 unreadable tonight: PMC bot check, Europe PMC error).
