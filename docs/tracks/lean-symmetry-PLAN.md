# Is the left lean made by left/right differences in the data, and which? (MaleCNS, mirrored CB0683), plan

Written 2026-12-06 by an outside investigator (did not design or run the earlier lean tests),
before any run (AGENTS.md "Unbiased tests"). Written about 13:50 PT; first run started 13:55 PT.

## Why (observations from existing recordings, not tests)
From `runs/mirror-match` (level 0.17, seeds 1-16, every cell's spike count):
- The simulator has no notion of side, so a lean can only come from the wiring that was loaded or
  from which cells get smell input. Both are uneven in the male map: 883 left / 1343 right receptor
  cells get input (409 more have no side label and get none); wiring differs by side everywhere.
- The direct wiring onto the two DNa02 cells is even (excitatory 15,897 vs 15,776 synapses). The
  left one fires because its same-side partners (DNae007, DNa11, DNg75, DNa06, LAL011, LAL030_a)
  fire about twice as much; both DNa02 get the same crossed inhibition (about -16,000 synapse x spikes
  from the other side's AOTU019) when both antennae smell.
- With no smell at all the model brain is not quiet and not even: antennal-lobe local cells fire
  at 240-300 Hz, and a set of right-side cells fires steadily while the left twins are silent
  (humidity/temperature relay cells, e.g. VP5+VP3_l2PN 100 Hz right / 0 left, driven by humidity
  receptor cells HRN_VP5 that receive no stimulus but fire 57 Hz right / 5 Hz left).

## Question
Does the equal-smell left lean disappear when left/right differences in the data are evened out,
and which kind of difference carries it: the wiring (cell-type level), the receptor populations
that get smell input, sense-organ cells firing without a stimulus, or the single right CB3065?

## Arms (each differs from baseline in one diagnostic; all symmetric, applied to both sides)
Mirrored model (defaults), still fly, level 0.17, 2 s, arms none / both / left / right.
`scripts/lean_audit_run.py --diag ...` wraps `scripts/still_fly_smell_sides.py` unchanged.
1. baseline: nothing changed.
2. balance + drop_one_sided: for every cell type with cells on both sides, left and right cells get
   the same mean input from each presynaptic group (type; same/opposite/midline side; sign); input
   groups that reach one side only are switched off.
3. equal_receptors: per receptor type the same number of cells is driven on each side (the smaller
   side's count; the choice of cells is fixed by a seeded draw).
4. balance + drop_one_sided + equal_receptors: both (wiring and input evened).
5. silent_sensory: sense-organ cells other than smell receptors cannot fire (they get no stimulus).
6. silence CB3065 (both sides).
7. balance_al + drop... not used; instead balance_al: wiring evened only for inputs to receptor and
   antennal-lobe cells.
8. balance_rest: wiring evened only for inputs to all other cells.
Arms 1-4 run first, 5-8 second (4 brains at once). Arms 7-8 are only read if arm 2 removes the lean.

## Seeds
Stage 1 (screen): seeds 65-72 (never used before), all arms, matched across arms.
Stage 2 (final test of the diagnostic that removes most of the lean in stage 1, plus baseline):
held-out seeds 73-88, run once.

## Input check (rule 4)
Per arm: receptor spikes per side in each smell arm, and DM1/VA2 relay spikes per side. A
diagnostic counts only if the DM1/VA2 relays in "both" still fire at least 50% of baseline (smell
still arrives). For equal_receptors the receptor spikes per side must be within 10% of each other.

## Measure and rules, fixed now
Lean = (left DNa02 - right DNa02) in "both" minus the same in "none", per seed; mean and SE.
Not paired across arms (any change reshuffles a trial): differences use the Welch SE.
A diagnostic "removes the lean" if all hold:
(a) its lean is below one third of baseline's and within 2 SE of zero (or reversed);
(b) left + right DNa02 spikes in "both" are at least 50% of baseline's (not just silenced);
(c) mirror check: left-only smell gives left DNa02 > right DNa02 and right-only smell gives
    right DNa02 > left DNa02 (the brain still turns toward a one-sided smell).
"Reduces" = lean falls by more than 2 Welch SE but (a) fails. "No effect" otherwise.
Counts for "the lean comes from left/right differences in the data": arm 4 removes the lean.
Counts against (would point at something else, e.g. differences inside a cell type or the
simulator): arm 4 leaves the lean above two thirds of baseline.
Stage 1 ranks; only stage 2 (16 held-out seeds) supports a claim to the owner, after an
independent review (rule 9).

## What it cannot show
Evening out is a diagnostic, not a model fix: it does not say which side of the male map is the
faulty one, nor whether a real fly has the same difference. Type-level balancing leaves differences
between cells of one type, cells without a type or side label, and cell types that exist on one side
only. Held-still fly, constant smell, one level, 2 s; DNa02 counts are small (0-8 spikes).
Nothing about walking toward food.

## Amendment 1 (about 13:59 PT; arms 1-4 running, only the first baseline trials seen; before arms 5-8 start)
More tracing of the existing `runs/mirror-match` recording (observation) found a second uneven
path besides CB0683: the lateral-horn output cells LHPD2a1 (4 left / 5 right cells) fire 342 spikes
on the left and 27 on the right with smell on both antennae. They feed SMP177 -> CRE011 ->
VES011 / LAL030_a / VES005 -> the DNa02 partners, and this path answers mainly when both antennae
smell (SMP177 left: 2.8 spikes left-only, 33 both). On the right, the inhibitory cell LHCENT2 gets
twice the synapses from the DM1 relay (175 vs 90), fires more (251 vs 182 spikes) and has 298 vs 181
synapses onto LHPD2a1, while the DM1 relay's own synapses onto LHPD2a1 are fewer (235 vs 361).
The second batch therefore becomes (replacing arms 7-8, which move to a third batch if arm 2
removes the lean):
5. silent_sensory. 6. silence CB3065. 7. silence LHPD2a1 (both sides). 8. silence LHCENT2 (both sides).
Same seeds 65-72, same rules. Extra reading for arm 8, fixed now: LHPD2a1 spikes per side in
"both" (does the right side recover to at least half the left?). Arm 7 "carries the lean" by the
same rule (a)-(c); a fall of the lean with LHPD2a1 off and a recovery of the right side with
LHCENT2 off would together point at the lateral-horn path.

## Amendment 2 (about 14:07 PT; arms 1-4 partly seen while running, arms 5-8 queued and unseen; before arms 9-12 start)
Seen so far (seeds 65-69, incomplete, not a result): with the wiring evened (arm 2) the "both"
arm no longer favours the left (left/right DNa02 about 2/1.4 against 4.3/0.8 in baseline) and the
one-sided arms still turn toward the smell; evening the receptor populations alone (arm 3) leaves
the lean. So the third batch localises the wiring difference. Same seeds 65-72, same rules.
9.  balance (wiring evened, one-sided input groups kept): is switching off one-sided groups needed?
10. balance_al: only inputs to receptor and antennal-lobe cells evened.
11. balance_rest: only inputs to all other cells evened.
12. balance_only LHPD2a1+LHCENT2: only the inputs to these two lateral-horn cell types evened.
Fourth batch, fixed now, run only if neither 10 nor 11 alone removes the lean or to narrow further:
13. balance_only LHPD2a1+LHCENT2+CB0683+CB3065+ORN_DP1m (both traced paths).
14. balance_only CB0683+CB3065+ORN_DP1m (the CB0683 path alone).
Reading, fixed now: a path "carries the lean" only if evening it removes the lean by rules (a)-(c);
"reduces" otherwise as defined above. With 8 seeds the SE of a lean is about 0.7 spikes, so
differences under about 2 spikes between arms are not resolved at this stage.

## Amendment 3 (14:08 PT; before arms 1-4 are complete or scored; scheduling only)
To save time the third batch runs arms 10 and 11 (seeds 65-72) together with stage 2 for arm 2:
baseline and balance + drop_one_sided on the held-out seeds 73-88 (run once). Stage 2 for arm 2 is
read only if the complete stage 1 (seeds 65-72) shows that arm 2 removes or reduces the lean; if it
does not, the stage 2 runs are reported as such and no claim is made. Arms 9 and 12-14 move to a
fourth batch. A targeted arm that removes the lean in stage 1 gets its own stage 2 run on seeds
73-88 against the same stage 2 baseline.

## Stage 1 result, arms 1-4 (14:20 PT, seeds 65-72, n=8, `scripts/lean_audit_score.py`; a screen, not yet a claim)
All four replicate checks identical. Lean = left - right DNa02 in "both" minus "none", mean +/- SE.

| arm | lean | DNa02 L / R, both | left-only L / R | right-only L / R | verdict by the pre-set rules |
|---|---|---|---|---|---|
| 1 baseline | +3.38 +/- 0.73 | 4.12 / 0.62 | 4.75 / 0.00 | 0.00 / 2.50 | - |
| 2 wiring evened (balance + drop one-sided) | +0.62 +/- 0.78 | 2.12 / 1.38 | 2.88 / 0.00 | 0.00 / 3.12 | removes the lean (a, b, c hold; fall 2.75, Welch SE 1.07) |
| 3 receptor populations evened | +5.50 +/- 0.89 | 5.38 / 0.12 | 7.12 / 0.00 | 0.00 / 2.25 | no effect shown (lean not lower; 1.8 Welch SE higher) |
| 4 both | -0.12 +/- 0.67 | 0.88 / 0.88 | 3.38 / 0.00 | 0.00 / 2.38 | lean gone, but rule (b) fails (DNa02 total in "both" 1.75, under half of baseline's 4.75): "reduces" |

Input checks: receptors per side in arm 3/4 "both" 35,040 / 34,947 and 34,818 / 35,112 (within 1%);
DM1/VA2 relays in "both" stay within 10% of baseline in every arm. In arm 2 the cells on both traced
paths become even in "both" (CB0683 56 / 58, LHPD2a1 134 / 170, SMP177 14 / 14, CRE011 22 / 22,
PS322 2 / 2; baseline 85 / 45, 340 / 26, 31 / 6, 55 / 19, 9 / 0).
Deviation from the plan's wording: "counts for" was tied to arm 4; arm 4's lean is zero but it fails
guard (b), so the stage 1 support rests on arm 2. Stage 2 (seeds 73-88) for arm 2 goes ahead.

## Amendment 4 (14:40 PT; arms 5-8 running, partly seen, not scored; before any run below starts)
Seen so far in the second batch (seeds 65-69, incomplete, not a result): with the unstimulated
sense-organ cells switched off (arm 5) the right DNa02 fires in "both" (left/right about 5.2 / 4.2
against 4.6 / 1.0 in baseline on the same seeds) while CB0683 stays uneven (80 / 37); CB3065 off
(arm 6) leaves the lean. In the recordings the only unstimulated sense-organ cells that fire are
the humidity and temperature receptor cells HRN_VP5, HRN_VP1d, TRN_VP1m, TRN_VP2 (36 typed cells).
The remaining runs are therefore re-ordered (this replaces the third and fourth batches of
Amendments 2-3; arms 9-14 are dropped unless time allows, and are then labelled as extra):
Stage 2 (held-out seeds 73-88, run once): baseline; arm 2 (wiring evened); arm 5 (silent_sensory).
Stage 1 additions (seeds 65-72), a mirrored one-factor set on the four receptor types above:
15. the four types off on both sides;
16. off on the right only;  17. off on the left only (mirrored arm, rule 2);
18. right HRN_VP5 only (8 cells).
Readings fixed now: the idea "humidity/temperature receptor cells that fire with no stimulus, mostly
on the right, hold the right DNa02 down" predicts that 15 and 16 remove or reduce the lean and 17
does not (17 should leave it or raise it). Against: 17 lowers the lean as much as 16, or 15 has no
effect although arm 5 does (then other unstimulated cells matter). 18 is exploratory.
Stage 2 verdicts use the same rules (a)-(c) against the stage 2 baseline.

## Stage 1 result, arms 5-8 (15:10 PT, seeds 65-72, n=8; a screen, not yet a claim)
Replicate checks identical in arms 5-7. Baseline lean +3.38 +/- 0.73 (DNa02 L / R in "both" 4.12 / 0.62).

| arm | lean | DNa02 L / R, both | left-only L / R | right-only L / R | verdict by the pre-set rules |
|---|---|---|---|---|---|
| 5 unstimulated sense-organ cells off | +0.25 +/- 0.99 | 4.12 / 3.75 | 6.38 / 0.00 | 0.88 / 4.00 | removes the lean (a, b, c hold; fall 3.12, Welch SE 1.23) |
| 6 CB3065 off | +3.88 +/- 0.74 | 4.38 / 0.38 | 6.38 / 0.12 | 0.12 / 5.50 | no effect shown |
| 7 LHPD2a1 off | +2.00 +/- 0.63 | 2.38 / 0.25 | 5.25 / 0.00 | 0.00 / 3.12 | no effect shown (fall 1.38, Welch SE 0.96; left DNa02 lower, right stays near zero) |
| 8 LHCENT2 off | - | - | - | - | stopped by hand at 14 of 32 trials to free a brain slot; not scored (deviation) |

Arm 5 differs from arm 2 in how the lean goes: the right DNa02 now fires in "both" (3.75, baseline
0.62) and the left is unchanged, while CB0683 (79 / 36) and LHPD2a1 (339 / 25) stay uneven. Arm 6:
CB3065 off raises the right-only response (5.50, baseline 2.50) but not the equal-smell balance.
Post-hoc trace in `runs/mirror-match` (observation): the right humidity receptor cells HRN_VP5
(8 right / 4 left; they get no stimulus but are excited by local antennal-lobe cells and by each
other) fire 57 Hz and drive the right descending cells DNb05 (437 synapses) and DNp12, which drive
inhibitory cells (DNg56, GNG194, IN12B014, PS100, AN02A002) onto the right DNa02 partners.
Deviations: the one-sided-silencing option and the job queue were added to
`scripts/lean_audit_run.py` / `runs/outside-audit/queue.sh` after stage 1 began (Amendment 4);
the stage 2 run for arm 2 is queued last and may be cut for time.

## Amendment 5 (15:32 PT; stage 2 runs at 44 of 64 trials and partly seen, arms 16-17 scored; before the run below starts)
Cut for time: the stage 2 run for arm 2 (wiring evened) and arm 18 are not run; arm 2 stays a stage 1
screen. Added, exploratory (stage 1 level, n=8): does the stronger side win once the unstimulated
sense-organ cells are off? Arm 19: silent_sensory at the weak base level of
`low-level-balance-PLAN.md` (0.044), arms none, 0.044:0.044, 0.044:0.132 (right 3x), 0.132:0.044
(left 3x), seeds 49-56, compared with the unchanged-model trials of the same seeds already in
`runs/low-balance/p1` and `p2` (the run is deterministic; `check-seed1` tests that the wrapper
reproduces an earlier recording exactly). Turn signal = left - right DNa02 minus the none arm.
Rule as in that plan: steers toward the stronger side if right 3x gives a signal below -2 SE and
left 3x above +2 SE; against if right 3x stays above +2 SE (unchanged model: +1.69 +/- 0.50, n=16).

## Stage 1 result, arms 15-17 (15:52 PT, seeds 65-72, n=8; a screen, not yet a claim)
Replicate checks identical. Baseline lean +3.38 +/- 0.73 (DNa02 L / R in "both" 4.12 / 0.62).

| arm | cells off | lean | DNa02 L / R, both | left-only L / R | right-only L / R | by the pre-set rules |
|---|---|---|---|---|---|---|
| 15 four humidity/temperature types, both sides | 48 | +1.62 +/- 0.96 | 4.62 / 2.88 | 6.38 / 0.00 | 0.88 / 4.00 | (a) false, (b) true, (c) true; fall 1.75, Welch SE 1.21: no effect shown |
| 16 the same, right side only | 25 | +1.25 +/- 0.84 | 3.25 / 1.88 | 6.38 / 0.12 | 1.50 / 3.25 | (a) false, (b) true, (c) true; fall 2.12, Welch SE 1.11: no effect shown |
| 17 the same, left side only (mirror arm) | 23 | +3.75 +/- 1.03 | 4.25 / 0.88 | 6.75 / 0.25 | 1.38 / 3.88 | fall -0.38, Welch SE 1.26: no effect shown |

Reading against Amendment 4: the direction is as predicted (15 and 16 lower the lean, 17 does not),
but at n=8 neither 15 nor 16 meets the pre-set rule, so the four types alone are NOT shown to be the
cause by this plan's rule. Post-hoc (not a pre-set measure): right DNa02 in "both" per seed rises
from 0.62 +/- 0.26 (baseline) to 2.88 +/- 0.58 (arm 15; paired rise 2.25 +/- 0.59), 1.88 +/- 0.61
(arm 16; paired rise 1.25 +/- 0.75) and 0.88 +/- 0.35 (arm 17; paired rise 0.25 +/- 0.41).
Observation from the baseline recordings (`all_counts.npz`, s1 and s2): of the 15,302 cells arm 5
switches off, only 46-48 fire at all: 46 of the 48 humidity/temperature cells (HRN_VP1d 10 L / 8 R
at about 97 Hz each; HRN_VP5 8 R at 57 Hz, 4 L at 5-6 Hz; TRN_VP1m 5 L / 6 R; TRN_VP2 4 L / 3 R;
about 6,100 spikes per 2 s together, the same with and without smell) and one or two untyped left
nerve-cord sensory cells (17-74 spikes). So arm 5 and arm 15 differ only by those one or two cells;
their leans (+0.25 +/- 1.00 and +1.62 +/- 0.96) cannot be told apart at n=8.

## Stage 2 result, held-out seeds 73-88 (15:50 PT, n=16, used once; `scripts/lean_audit_score.py`)
Replicate checks identical in both runs. Wrapper check: `runs/outside-audit/check-seed1` (baseline
through `lean_audit_run.py`, seed 1) reproduces `runs/mirror-match` seed 1 exactly, every cell's
count in all four arms.

| run | lean | DNa02 L / R, both | left-only L / R | right-only L / R | none L / R |
|---|---|---|---|---|---|
| baseline | +4.75 +/- 0.70 (SD 2.82) | 4.44 / 0.12 | 5.81 / 0.00 | 0.06 / 3.81 | 0.06 / 0.50 |
| arm 5: unstimulated sense-organ cells off | -1.00 +/- 1.01 (SD 4.03) | 2.94 / 4.69 | 6.94 / 0.19 | 1.81 / 5.88 | 0.25 / 1.00 |

Fall 5.75, Welch SE 1.23 (paired by seed: 5.75 +/- 0.90, 15 of 16 seeds fall). Rules: (a) true
(-1.00 is under one third of 4.75 and within 2 SE of zero), (b) true (DNa02 total in "both" 7.62 vs
4.56), (c) true. Input check: receptors and DM1/VA2 relay cells unchanged (receptors L / R 35,615 /
48,250 vs 35,607 / 48,232; relays 477 / 504 vs 474 / 501). By the pre-set rule arm 5 removes the
lean on held-out seeds. Per seed in "both": baseline left > right in 15 of 16 (1 tie); arm 5 right >
left in 11, left > right in 5.
Not removed by arm 5 (observation): CB0683 81 / 36, LHPD2a1 340 / 26, SMP177 23 / 3 stay uneven;
the other turn cells still fire more on the left in "both" (DNa06 34 / 16, DNg75 20 / 7, DNa11
16 / 9, PS322 14 / 3); with smell on the right only the left DNa02 fires 1.81 (with smell on the
left only the right fires 0.19).
Stage 2 for arm 2 (wiring evened) was cut for time (Amendment 5): arm 2 stays a stage 1 screen.

## Arm 19 result (15:57 PT, weak level 0.044, seeds 49-56, n=8, `scripts/lean_audit_ratio.py`; stage 1 level)
Replicate check identical. Turn signal = left - right DNa02 minus the none arm, mean +/- SE.

| smell left : right | unchanged model, same seeds (`runs/low-balance`) | arm 5 (unstimulated sense-organ cells off) |
|---|---|---|
| 0.044 : 0.044 | +3.12 +/- 0.72 (DNa02 L / R 3.25 / 0.50) | +3.38 +/- 0.84 (3.75 / 0.75) |
| 0.044 : 0.132 (right 3x) | +2.00 +/- 0.60 (2.50 / 0.88) | +1.88 +/- 0.61 (4.50 / 3.00) |
| 0.132 : 0.044 (left 3x) | +8.75 +/- 0.88 (8.62 / 0.25) | +4.25 +/- 1.49 (7.12 / 3.25) |

By the pre-set rule this counts AGAINST "with these cells off the stronger side wins": right 3x
stays above +2 SE (+3.1 SE). At the weak level switching the cells off does not remove the left
lean with equal smell either (+3.38 vs +3.12). It does release the right DNa02 when one side is
3x (3.00 and 3.25 vs 0.88 and 0.25). So the result of stage 2 (lean gone at level 0.17) does not
carry over to the weak level: a second left-favouring factor remains.

## Amendment 6 (15:58 PT; after the arm 19 result; before any run below starts)
Deviation: the stage 2 run for arm 2 (cut in Amendment 5) is reinstated because the machine is free
again, and two ratio runs are added to ask whether the remaining left-favouring factor is in the
left/right wiring differences.
20. arm 2 (wiring evened, one-sided input groups off), stage 2: level 0.17, held-out seeds 73-88,
    arms none/both/left/right, against the stage 2 baseline, rules (a)-(c) as fixed above.
21. arm 2 at the weak level: 0.044, seeds 49-56, arms none, 0.044:0.044, 0.044:0.132, 0.132:0.044.
22. arm 2 and arm 5 together, same level, seeds and arms as 21.
Rule for 21 and 22, as in Amendment 5: steers toward the stronger side if right 3x gives a signal
below -2 SE and left 3x above +2 SE; against if right 3x stays above +2 SE. Equal smell: lean gone
if the 0.044:0.044 signal is within 2 SE of zero and under one third of the unchanged model's
(+3.12). Readings fixed now: if 21 passes, wiring differences alone make the weak-level lean; if
only 22 passes, both factors are needed; if neither passes, the weak-level lean has a cause this
audit has not found. Stage 1 level (n=8); seeds 49-56 were already seen for the unchanged model and
arm 19. Arm 2 changes a large part of the wiring at once (most connection rows rescaled), so a pass
says "left/right differences in the wiring data" and not which ones.

## Amendment 7 (16:00 PT; runs 21-22 just started and run 20 about to start, nothing of them seen; before the runs below start)
Observation that prompts it (recordings `s2-silentsens`, `s1-ratio-silentsens`; not a test): with the
unstimulated sense-organ cells off, the right descending cell DNb05 still fires about 150 spikes per
2 s with no smell (left about 21) and the inhibitory right DNg56 about 72 (left 4). DNb05 is driven
by local antennal-lobe cells that fire 250-300 Hz with no smell: the excitatory-labelled lLN2X04 and
lLN1_bc make 80 and 77 synapses on the right DNb05 but 34 and 42 on the left, and the inhibitory
lLN2P_c makes 36 on the right but 112 on the left.
Idea: this standing right-side drive (through DNb05) is the brake that still holds the right turn
cells down at the weak level.
23. arm 5 plus DNb05 off on both sides (2 cells): level 0.044, seeds 49-56, arms none, 0.044:0.044,
    0.044:0.132, 0.132:0.044; rule as for 21 and 22, compared with arm 19 (arm 5 alone, same seeds).
24. DNb05 off on both sides alone: level 0.17, seeds 65-72, arms none/both/left/right, against the
    stage 1 baseline with rules (a)-(c). Run only if time allows.
Against the idea: 23 leaves the equal-smell signal and the right-3x signal where arm 19 has them
(+3.38, +1.88; within 2 SE of the difference). Stage 1 level (n=8), exploratory; DNb05 off also
removes whatever DNb05 does for turning itself, so a pass says "through DNb05", not "only the
standing drive".

## Independent reviews (rule 9; agent a37ba87c05818e2e8, did not design or run the tests; read-only)
First review (stage 1, arms 1-8): all numbers reproduced. Corrections adopted: arms 2 and 5 change
many things at once (arm 2 rescales 83% of connection rows and drops 4.5% of strength; arm 5 covers
15,302 cells); stage 1 is a screen (n=8, 6+ arms, unadjusted p about 0.02-0.05, amendments written
after partial views); arm 2 also lowers the left response; arm 4 is reported as (a) true, (b) false,
not as "reduces"; arm 5 lean SE is 1.00; arm 6 is "no change detected" (about 2 spikes not
excluded); equal_receptors also removes the resting drive from 474 right cells; rule (c) is nearly
automatic; no sham control for arm 2; "not from the simulator" was not tested (code reading only).
Second review (stage 2, arms 15-17, arm 19, wrapper check): all numbers reproduced (stage 2 Welch
p 7e-5, survives correction for the arms screened). Corrections adopted:
- Stage 2: the lean is gone and the point estimate is reversed (-1.0 +/- 1.0; right > left in 11 of
  16 seeds); total DNa02 rose (4.56 to 7.63), so it is not silencing; the DNa02 pair became less
  side-specific (left DNa02 with right-only smell 1.81, baseline 0.06), which rule (c) misses.
- Arms 15-17: "unresolved at n=8". The pre-set "against" wording of Amendment 4 ("15 has no effect
  although arm 5 does") is literally met, although arms 5 and 15 cannot be told apart (difference
  1.4 +/- 1.4); right-off vs left-off differ by 2.5 +/- 1.3 (p about 0.08). The paired figures in
  the arms 15-17 section are post-hoc; the Welch figures are the plan's.
- Cells that fire among the 15,302: 48 fire at least once; 45 belong to the four named types
  (HRN_VP1d 10 L / 8 R, HRN_VP5 8 R / 2 of 4 L, TRN_VP1m 5 L / 6 R, TRN_VP2 3 L / 3 R), plus one
  untyped left cell (about 42 spikes per trial), one HRN_VP1l and one TRN_VP3a (under 1 spike).
- Arm 19: at 0.044 "no change detected" in the equal-smell lean (+0.25 +/- 1.1); with the cells off
  the right DNa02 stays low with equal smell (0.75) but rises in the unequal arms, and the left-3x
  signal halves (paired -4.5 +/- 2.0). The unchanged-model side of the comparison was seen before
  Amendment 5; the weak-level unchanged runs were made earlier and the wrapper check covers 0.17
  only.
- Amendment 5 cut the stage 2 run for arm 2 while stage 2 was partly seen and Amendment 6
  reinstated it after the stage 2 result: its result is reported whatever it shows. Any further
  held-out run needs fresh seeds (89 or higher) and a fresh baseline.
Not adopted, with reason: the reviewer read `clamp_receptors` (off in this manifest) as the rule in
question. The rule meant is the "measured" antennal-lobe variant, which this manifest does use
(`"antennal_lobe": "measured"`; `antennal_lobe.measured_exclusions`, `onto_receptors`): it removes
excitation onto cells whose type starts with ORN_ only. That humidity/temperature receptor cells
fire because excitation onto them was kept follows from the model (a cell with no stimulus fires
only from synaptic input); which senders drive them is an observation from recordings, not a test.

## Result, arms 21-23 (16:25 PT, weak level 0.044, seeds 49-56, n=8, `scripts/lean_audit_ratio.py`; stage 1 level)
Replicate checks identical. Turn signal mean +/- SE (DNa02 L / R in brackets).

| smell left : right | unchanged | 19: sense-organ cells off | 21: wiring evened | 22: both (21 + 19) | 23: 19 + DNb05 off |
|---|---|---|---|---|---|
| 0.044 : 0.044 | +3.12 +/- 0.72 (3.25 / 0.50) | +3.38 +/- 0.84 (3.75 / 0.75) | -0.50 +/- 0.42 (0.62 / 1.00) | -0.75 +/- 0.62 (0.75 / 1.25) | +3.75 +/- 0.96 (4.00 / 0.50) |
| 0.044 : 0.132 (right 3x) | +2.00 +/- 0.60 (2.50 / 0.88) | +1.88 +/- 0.61 (4.50 / 3.00) | -2.75 +/- 0.65 (0.38 / 3.00) | -1.75 +/- 0.62 (4.75 / 6.25) | -1.75 +/- 1.19 (3.38 / 5.38) |
| 0.132 : 0.044 (left 3x) | +8.75 +/- 0.88 (8.62 / 0.25) | +4.25 +/- 1.49 (7.12 / 3.25) | +0.88 +/- 0.55 (1.38 / 0.38) | +4.00 +/- 1.35 (7.62 / 3.38) | +3.50 +/- 1.99 (5.88 / 2.62) |

By the pre-set rules (Amendment 6, 7):
- 21 (wiring evened, one-sided input groups off): equal-smell lean gone (-0.50, within 2 SE of zero
  and under one third of +3.12); right 3x turns right (-4.2 SE); left 3x does not reach +2 SE
  (+1.6 SE), so "steers toward the stronger side" is NOT met in full. The response is much weaker
  (DNa02 total with equal smell 1.62 vs 3.75). Observation: with the wiring evened both DNb05 fire
  about 180 and both DNg56 about 85 with no smell, so the standing brake now sits on both sides.
- 22 (both changes): equal-smell lean gone (-0.75 +/- 0.62); right 3x -2.8 SE; left 3x +3.0 SE:
  the rule IS met, the turn command follows the stronger side. Per Amendment 6 this reads "both
  factors are needed" for steering by the stronger side, with the equal-smell lean at this level
  already removed by 21 alone.
- 23 (sense-organ cells off + DNb05 off): equal-smell signal stays where arm 19 has it (+3.75 vs
  +3.38), which counts against "the standing drive through DNb05 is what keeps the weak-level
  lean"; the right-3x signal moves from +1.88 +/- 0.61 to -1.75 +/- 1.19 (difference 3.6, Welch SE
  1.3) but does not reach -2 SE. Mixed; the idea is not supported for equal smell.
All stage 1 level (n=8; seeds seen before for the unchanged model). Arm 21/22 change most of the
wiring at once: they say the weak-level lean sits in left/right differences of the wiring data, not
which differences.
Deviation: arm 24 (DNb05 off alone, level 0.17, seeds 65-72) started 16:25 after these results.

## Amendment 8 (16:26 PT; after the arms 21-23 result; before the runs below start)
Arms 10 and 11 of Amendment 2 (never run) are run at the weak level, where the wiring matters, to
halve the search: where do the wiring differences that make the weak-level lean sit?
25. balance_al: only the inputs to smell receptors and antennal-lobe cells evened.
26. balance_rest: only the inputs to all other cells evened.
Level 0.044, seeds 49-56, arms none, 0.044:0.044, 0.044:0.132, 0.132:0.044; one-sided input groups
kept in both (so 25 + 26 together equal "balance" without the dropping of arm 21). Reading fixed
now: the equal-smell lean is "gone" in an arm if its 0.044:0.044 signal is within 2 SE of zero and
under one third of +3.12; if only 25 does it the differences are in the antennal lobe, if only 26
downstream of it, if neither then both parts or the one-sided groups are needed. Stage 1 level, n=8.

## Deviation (16:37 PT)
Arms 24 (DNb05 off alone), 25 (balance_al) and 26 (balance_rest) were stopped by hand after 3, 3 and
1 of 32 trials, unseen and not scored: the machine went to 93% load and trials took over two minutes
each. They remain open as the next localisation step. Only the stage 2 run for arm 2 keeps running.

## Stage 2 result, arm 2 (wiring evened, one-sided input groups off), held-out seeds 73-88 (16:59 PT, n=16)
Replicate check identical. Reported whatever it shows (cut in Amendment 5, reinstated in Amendment 6
after the stage 2 result for arm 5 was known).

| run | lean | DNa02 L / R, both | left-only L / R | right-only L / R | none L / R |
|---|---|---|---|---|---|
| baseline | +4.75 +/- 0.70 | 4.44 / 0.12 | 5.81 / 0.00 | 0.06 / 3.81 | 0.06 / 0.50 |
| arm 2 | +0.75 +/- 0.25 (SD 1.00) | 1.12 / 0.81 | 3.06 / 0.00 | 0.00 / 3.69 | 0.06 / 0.50 |

Fall 4.00, Welch SE 0.75 (by seed 4.00 +/- 0.71, 13 of 16 fall). Rules: (a) false (under one third
of baseline, but +0.75 is 3 SE above zero: a small left lean remains); (b) false (DNa02 total in
"both" 1.94 vs 4.56, 42%: the equal-smell response itself is mostly gone); (c) true. By the pre-set
wording arm 2 "reduces" the lean and does not "remove" it. In "both", left > right in 5 seeds, right
> left in 2, tie in 9. Path cells are even (CB0683 58 / 56, LHPD2a1 136 / 171, SMP177 14 / 14,
PS322 2 / 2, DNa06 7 / 8). So with the wiring evened the equal-smell turn command at this level is
weak on both sides rather than balanced at the baseline's strength; the stage 1 reading of arm 2
("removes") is not confirmed on held-out seeds.

## Third independent review (rule 9; same reviewer; stage 2 for arm 2 and arms 21-23)
All numbers reproduced. Corrections adopted:
- Arm 2, stage 2: the fall (Welch p 4e-5) comes mostly from a lower left response (left-only 53% of
  baseline, left DNa02 in "both" 25%; right-only 97%). Arm 2 is a large bundle with no sham control
  of equal size, so the result reads "the lean is sensitive to this bundle of wiring changes", not
  "left/right wiring differences are shown to be the cause". Arm 2 vs arm 5 lean: 1.75 +/- 1.04.
- Arm 21: the equal-smell lean goes (21 vs 19: 3.88 +/- 0.94) mostly by collapse of the left
  response (equal-smell total 43% of unchanged); the weak-level rule had no guard like rule (b).
- Arm 22: signs follow the stronger side (-2.8 SE, +3.0 SE) but left 3x (+4.00) is larger than
  right 3x (-1.75) (sum +2.25 +/- 1.5: a remaining left bias is not excluded), both DNa02 fire in
  both unequal arms, and 22 vs 21 on left 3x differ by 3.12 +/- 1.46 only.
- Arm 23: equal-smell lean unchanged (+0.38 +/- 1.28; about 2.5 spikes not excluded), right-3x
  signal changes (+1.9 to -1.8, difference 3.6 +/- 1.3). Mixed; DNb05 is not shown to play no role.
- Overall wording: the tests show what the lean depends on, not separate "sources"; whether the two
  dependencies are independent was not tested (no run combines them at 0.17); the switch-like
  amplification by the turn cells is an interpretation of recordings, never tested.
- Not done: sham or "anti-balance" arm (double the existing asymmetry), mirrored-wiring run (swap
  left and right in the data and see whether the lean flips), arms 24-26.
