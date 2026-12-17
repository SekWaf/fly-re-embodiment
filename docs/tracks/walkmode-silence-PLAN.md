# Which left-side cells does the wind turn need? Silencing, held still, walking mode on (PLAN)

Registered 2026-12-08 05:50 PT, before any scored trial (0.2 s smoke on seed 145 is engineering; it reproduced the
walkmode-groups smoke exactly). Owner away; D-FLY-5/6 unanswered; walking mode and mirroring stay OFF by default.
Exploratory. Design: advisor 4 (Fable 5.2 high via the owner's API, runs/orchestra/fable-answer-4.md, section 3).
Runner scripts/walkmode_silence_run.py; scorer scripts/walkmode_silence_score.py (committed with this plan, dry-run).

## Why
walkmode-groups: the left antenna's E wind cells turn the held-still brain -24.6 deg/s; mirrored copies on the right
do not (walkmode-mirror, unreadable run, observation). Wiring checks (scripts/mirror_dilution_checks.py,
mirror_layer_trace.py, right_input_deficit.py; observation): first relay cells respond alike on both sides; a few
left cells respond with no right counterpart response (AMMC003 one cell, DNb06, DNp21, DNg29); right DNb06 and DNp21
have 11% and 43% of their left twins' input; AMMC003 has no link to PS059; PS059 (inhibitor onto DNa02) rises on the
left only. Rule 3: before naming the path, test which left cells the turn needs.

## Fixed settings
Identical to walkmode-groups (same brain, config, seeds 145-156, smell 0.044, walking mode 177 Hz x 2 mV, gain 15
with left E scaled x 110/157, 4 s). The off|none and E_left|none arms must reproduce walkmode-groups' off and E_left
yaw exactly for every seed (engineering check; failure = "not readable").

## Arms per seed (14) = wind {off, E_left only} x silenced set:
none; AMMC003 body 521009; DNb06_L (10888); DNp21_L (13403); DNg29_L (10536); PS059_L (514988, 519399);
MDN + DNpe023 both sides (10763, 11288, 11332, 11410, 12348, 521624). Silencing = per-cell flag (no spikes, no
drive), set after every trial reset. 168 trials, 2 workers; one repeat per worker must be identical.
One factor per comparison: the silenced set, with its own wind-off arm.

## Measures
Wind turn T_k = yaw(E_left|k) - yaw(off|k) per seed (deg/s, + = left). Change R_k = T_k - T_none (+ = smaller
rightward turn). Also DNa02 L/R Hz per arm; PS059 and MDN spikes. Pairing by seed is real here for the reproduced
arms only; "beyond SD" = |mean| > SD of the 12 per-seed values; directional claims need >= 9/12 same sign.

## Input checks
(a) E_left cells' spikes per cell in E_left arms exceed wind off (mean > SD) for every silenced set. (b) Silenced cells
have 0 spikes in their arms. (c) off|none DNa02 L and R each >= 10 Hz (gate set below the observed seed spread of
earlier runs, 14.5-18.7 Hz means, so that it is not a coin flip). (d) reproduction of walkmode-groups (above).
Any failure: every prediction "not readable". Arms with DNa02 mean < 5 Hz on either side: "floor-limited".

## Predictions (each beyond SD, >= 9/12 seeds)
S1: silencing PS059_L reduces the turn (R > 0). Counts against: R within SD or < 0.
S2 (advisor): silencing AMMC003 521009 does not reduce the turn (R within SD; reported as "no detectable effect",
not "not needed", with mean/SD/n). Counts against: R > 0 beyond SD with >= 9/12. Beyond SD but under 9/12: "unclear".
A set whose silenced cells fire 0 spikes in E_left|none (summed over 12 seeds) is "not informative".
Each other set, descriptive with the same rule (no counts-against defined for these): "needed (partly)" if R > 0; "removes the turn" if additionally |T_k|
within its SD; "turn grows" if R < 0; else "no clear effect".

## Cannot show
A within-SD R is no detectable effect, not proof the cells are unneeded. Paths in a walking fly; whether the right hemisphere lacks the same cells in a real fly; sufficiency (only
necessity); effects of silencing on cells' other roles (each silencing arm also changes the wind-off baseline, which
is why T_k is measured against its own wind-off arm); other gains, smell levels, seeds.

## Plan review (2026-12-08 06:05 PT, independent agent, before any scored trial)
OK after two scorer fixes, applied: S2 gets an explicit "unclear" branch; a silenced set whose cells never fire in
E_left|none is "not informative". Reviewer checked the reset patch, per-arm silencing and its reset, flag vs weight
silencing (no gap junctions involved), seeds, arms, replicate index, reproduction check. DNa02 is one cell per side.

## Result (2026-12-08 06:45 PT; independent review 06:55: verdicts stand, re-score byte-identical, wording corrected)
runs/walkmode-silence/score.json; picture docs/results/2026-12-08-wind-turn-silencing.png. Readable: all input checks
pass, the off and E_left arms reproduce walkmode-groups exactly, no arm floor-limited, every silenced set active.
S1 "holds"; S2 "holds (no detectable effect)"; PS059_L "needed (partly)" (registered label; the plan has no
"reverses" category); AMMC003 521009, DNb06_L, DNp21_L, DNg29_L, MDN + DNpe023 "no clear effect".
Silencing the two left PS059 cells removes the rightward wind turn and flips it leftward: turn -24.6 deg/s (SD 18.1)
-> +83.0 (SD 36.5); change +107.6 (SD 33.7), 12/12 seeds. Left DNa02 falls with wind when PS059 is intact (18.7 ->
10.0 Hz) but rises when it is silenced (24.5 -> 37.2 Hz). This suggests the left wind cells reach DNa02 by an
excitatory route that PS059 normally overrides; the excitatory route itself was not identified. Other sets: all R
means within the seed SD, largest DNp21_L +10.2 (SD 15.9, 9/12).
Cannot show (review): which excitatory route, or whether PS059 acts directly on DNa02; sufficiency (necessity only);
a walking fly; other gains, smell levels, seeds; right-side silencing; within-SD is not proof of no role (effects
under ~15 deg/s undetectable); PS059 silencing also moves the wind-off baseline (left DNa02 18.7 -> 24.5); silencing
is all-or-none.
