# Does one weaker crossing link (hypothesis) stop the right antenna from steering? Held still, walking mode on (PLAN)

Registered 2026-12-08 08:30 PT, before any scored trial (0.2 s smokes on seeds 157 and 163 are engineering).
Owner away; D-FLY-5 (walking mode) and D-FLY-6 (mirror antenna) unanswered: both stay OFF by default. Exploratory.
Every weight change here is a diagnostic arm, never a model setting. Design: docs/tracks/mirror-loop-trace.md and advisor 5
(Fable 5.2 high via the owner's API, runs/orchestra/fable-answer-5.md, section 4).
Runner scripts/walkmode_entry_run.py; scorer scripts/walkmode_entry_score.py (committed with this plan, dry-run).

## Why (observation, not a test; docs/tracks/mirror-loop-trace.md, scripts/loop_rest_checks.py)
Left-antenna E wind turns the held-still brain right through left PS059 (walkmode-silence, readable). Left PS059's extra
drive comes from a loop of cells (PS234_R, PS047_b_R, PS196_a_R, PS261_R, WEDPN16_d_L ...) that switches on under
E_left in 12/12 seeds in all three saved runs, and sometimes at wind off (3/12 seeds, mirror run). Its mirror image
(PS234_L, PS047_b_L, PS196_a_L, WEDPN16_d_R) never switched on in any arm of any run. The loop's links are roughly
mirror-symmetric; the largest difference into it from a cell that fires alike on both sides is the single AMMC012
cell crossing the midline: left AMMC012 -> right PS234 109 synapses, right -> left 62; -> PS261 123 vs 98. One AMMC012
per side; the right one has 62% of the left one's excitatory input and 80% of its output.
Question (rule 3): is that crossing link what keeps the mirror loop off, or is it threshold/resting state in general?

## Fixed settings
Identical to walkmode-mirror (same brain with the mirrored right antenna, config, seeds 157-168, smell 0.044, walking
mode 177 Hz x 2 mV, gain 15, both antennae scaled C x 22/46, E x 110/157, 4 s). The as_is off / E_left / E_right arms
must reproduce walkmode-mirror's off / E_left / E_right yaw exactly for every seed (engineering check).

## Arms per seed (11)
Weight sets, applied after each trial reset (one AMMC012 -> PS234 edge and two AMMC012 -> PS261 edges per direction):
- as_is: unchanged.
- boost_R: right AMMC012 -> left PS234 x 1.758, -> left PS261 x 1.255 (totals equal the left -> right totals).
- cut_L (mirror control): left AMMC012 -> right PS234 x 0.569, -> right PS261 x 0.797 (equal the right -> left totals).
Winds: off, E_left, E_right (mirrored) under each set (9 arms); plus E_right at 1.4x and 2x input under as_is.
132 trials, 2 workers; one repeat per worker must be identical. One factor per comparison: the weight set (with its own
wind-off arm), or the input level.

## Measures
Primary, "wind-driven loop on" per seed: the opposite-side PS196_a (PS196_a_R for E_left, PS196_a_L for E_right) fires
>= 30 spikes per 4 s in that arm AND the same cell fires < 30 in the same seed's wind-off arm of the same weight set.
Seeds already on at wind off are reported per set; a set with >= 4 such seeds (for that cell) makes its loop prediction
"partial, not readable for loop".
Deviation/provenance: the threshold 30 was derived from the saved mirror run on these same seeds (E_left 39-67, 12/12;
mirrored E_right 1-20, 0/12; wind off, right PS196_a 4-56, 3/12 at or above 30), replacing a rise-over-wind-off rule,
before any scored trial of this plan (review 08:55 added the wind-off condition). The as_is arms therefore pass this
threshold by construction and carry no evidential weight.
Secondary: yaw shift = yaw(arm) - yaw(off, same set) (deg/s, + = left); DNa02 L/R Hz; PS059 L/R spikes.
"Beyond SD" = |mean| > SD of the 12 per-seed values; directional claims need >= 9/12 same sign.

## Input checks
(a) Driven E groups' spikes per cell exceed wind off (mean > SD). (b) as_is off DNa02 L and R each >= 10 Hz (means).
(c) Reproduction of walkmode-mirror (above). (d) Applied crossing totals equal the planned values in every set.
(e) Both repeats identical; seeds 157-168, 11 arms each. Any failure: every prediction "not readable".
Arms with DNa02 mean < 5 Hz on either side: "floor-limited", their yaw not scored (loop measure still reported).

## Predictions
X1 (boost_R makes the right antenna steer): wind-driven loop on under E_right|boost_R in >= 9/12 seeds AND yaw shift > 0 beyond SD
with >= 9/12. Counts against: loop on in <= 3/12 seeds. Otherwise "partial".
X2 (cut_L stops the left antenna): wind-driven loop on under E_left|cut_L in <= 3/12 seeds AND change R = shift(E_left|cut_L) -
shift(E_left|as_is) > 0 beyond SD with >= 9/12. Counts against: loop on in >= 9/12 seeds. Otherwise "partial".
X3 (descriptive, input level): seeds with wind-driven loop on under E_right x1.4 and x2 (as_is), and their yaw shifts. If the loop
comes on at x1.4 or x2, the loop can also be switched on by input strength; this does not rule out the link as well.
Verdict: "consistent with the crossing link accounting for the side difference (held still, this model)" if X1 and X2 hold; "counts against the
crossing link" if both count against; otherwise "partial".

## Cannot show
Whether 109 vs 62 is a real left/right difference or incomplete tracing (the right AMMC012 has 80% of the left one's
output); anything in a walking fly; whether the loop latches after wind stops (no pulse arm; the model has no fatigue);
whether the loop exists or acts like this in a real fly (cell names not found in the female map); other gains, smell
levels, seeds; the mirrored right antenna itself is a [PROPOSED] option. The boosted weights are a diagnostic, not a
proposal. No sham arm: not shown that the changes act only through the intended edges (a matched-size non-loop edge
change was not run). X1 and X2 share seeds and are not independent samples (paths reshuffle within ~0.05 s).

## Plan review (2026-12-08 08:55 PT, independent agent, before any scored trial)
Fix first, three fixes, applied: wind-driven loop-on needs the same seed's wind-off level < 30 (a set with >= 4 seeds
already on at wind off is "partial, not readable for loop"); threshold provenance labelled as a deviation; verdict and
X3 wording weakened, title marked hypothesis. Also applied: reproduction check compares spike counts as well as yaw;
applied crossing totals recorded for every trial; no-sham and shared-seed limits added to "Cannot show". Reviewer
confirmed the weight mechanism (no leak between arms, as_is weights byte-identical to walkmode-mirror), edge selection,
totals and factors, and scorer-plan agreement.

## Result (2026-12-08 09:25 PT; independent review 09:40 + addendum 09:50: verdicts stand, re-score identical, numbers recomputed, wording corrected)
runs/walkmode-entry/score.json. Readable: all input checks pass; the as_is arms reproduce walkmode-mirror exactly (yaw
and every cell's spike count); repeats identical; applied crossing totals as planned in every trial. Only E_right x2
is floor-limited (DNa02 1.5 / 1.2 Hz). Seeds with the loop already on at wind off: 3/12 for right PS196_a (E_left
arms), 0/12 for left PS196_a (E_right arms) - below the 4-seed limit.
- X2 holds. With the left -> right crossing weights set to the right -> left values (x0.57 / x0.80, a partial cut, not
  removal), the loop is mostly off under E_left: wind-driven loop on in 1 of the 9 seeds that were off at wind off, vs
  9 of those 9 under as_is (3 of 12 seeds excluded: already on at wind off). The rightward turn is no longer beyond
  spread: shift -25.1 (SD 11.7, 0 left / 12 right) -> +4.8 (SD 11.4); change +29.9 (SD 17.3), 11/12 seeds.
- X1 partial. Strengthening the right -> left link switches the mirror loop on under mirrored E_right in 12/12 seeds
  (left PS196_a rise +36.2, SD 10.5), but the brain does not turn left: shift +3.3 (SD 10.3), 6 seeds left, 6 right.
- X3 (descriptive): more mirrored input alone (x1.4, x2) never switches the loop on (0/12 each); x2 floors DNa02
  (1.5 / 1.2 Hz), so its yaw is not scored; x1.4 and x2 yaw shifts are -3.3 and -6.1 deg/s, within spread.
- Verdict (registered rule): "partial".

Observation, not a test (why X1 stops short; spikes per 4 s, both PS059 cells per side; DNa02 Hz): wind off: PS059 L
92.0, R 48.9; DNa02 L 16.4, R 14.5. E_left as_is: PS059 L 150.6 (+58.6), R 73.8 (+24.9); DNa02 L 9.6, R 14.2. E_right
boost_R: PS059 L 105.5 (+13.5), R 105.8 (+56.9); DNa02 falls on both sides (L 16.4 to 11.7, R 14.5 to 8.9). So the
switched-on mirror loop raises right PS059 about as much as the left loop raises left PS059, but left PS059 starts about
twice as high (per-seed ratio 1.2-2.9), and the two end level. This is consistent with, but does not show, a second
difference at or around PS059. Resting inputs (scripts/ps059_rest_inputs.py; weight x wind-off spikes): PS059 L 42,969
vs R 18,138; the largest difference is the same-side PS019 cells (16,014 vs 1,927; weights PS019 -> PS059 alike, 701 vs
668); left PS019 fires far more than right at wind off (PS019 spikes per 4 s summed over its 2 cells per side, mean over
trials: 45.9 vs 5.8 here; 23.2 vs 1.9 in walkmode-groups off; same seeds and graph, not independent).
Reading (observation): a partial cut of the left -> right crossing link removes the left-antenna turn in this model,
held still. Not shown to be necessary in a real fly; one weight set with no sham edge change cannot rule out a
non-specific effect. A matching link on the other side switches the mirror loop on but does not steer; the numbers
point to a second, untested difference: left PS059 rests at about twice the right one's rate, and the largest single
part of its resting input difference (14,087 of 24,831) comes from same-side PS019 (weight x resting spikes; a linear
sum, not a causal test).
Cannot show (review): only a partial cut and one boost level, no dose-response; the loop-on threshold of 30 is a
deviation fitted on the same seeds; the loop result rests on 9 seeds (3 already on at wind off excluded); yaw shifts of
3-5 deg/s are inside the seed SD of about 10; PS059 and DNa02 are summed over cells, so which cell drives left PS059 is
unresolved; another route from left-antenna wind to the loop is not ruled out; why PS019 is lopsided at rest; the PS019
asymmetry and the weight x spikes split are descriptive (no arm silences left PS019 or equalises its rate, so whether it
causes the PS059 difference is untested); whether either difference is real biology or tracing.

Clock correction (2026-12-08 09:30 PT, real clock): times written in this file after about 07:30 ran ahead of the real clock by up to ~1.3 h. Authoritative times are the git commit times (plan committed 07:49/07:52, run 07:53-09:16, result committed 09:19); the order plan -> review -> run -> result is unchanged.
