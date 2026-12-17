# Mirrored right antenna, held still, walking mode on (PLAN)

Registered 2026-12-08 04:05 PT, before any scored trial (0.2 s smokes on seed 157 are engineering).
Owner away. D-FLY-5 (walking mode) and D-FLY-6 (mirror the left antenna's wind cells) are NOT answered: both stay
OFF in the model default; this is an exploratory test to give the owner evidence for D-FLY-6.
Runner scripts/walkmode_mirror_run.py (new off-by-default config `malecns_mirror_antenna_wind`, code
malecns.mirror_antenna_wind_cells, labelled [PROPOSED]); scorer scripts/walkmode_mirror_score.py (committed with this
plan, dry-run before scoring).

## Why
docs/tracks/walkmode-groups-PLAN.md: at equal summed input, the left antenna's E wind cells turn the held-still brain
-24.6 deg/s (11/12), the right antenna's E cells -1.4 (within noise). The male map's right antenna is partly traced
(outgoing contacts 172k vs 473k; 95 unidentified fragments, mostly unconnected). Question: if the right antenna's
wind cells are replaced by mirrored copies of the fully traced left ones, do they steer the brain the other way, so
wind from either side turns it?

## The option (built tonight, off by default)
203 copies (left JO zone C 46 + E 157) added on the right, ids 9e9 + original. Each copy gets the original's inputs
and outputs with every partner replaced by its contralateral counterparts (same group, else same type, else kept),
synapses split evenly; copies of other left wind cells map to their own copies. Smoke report (after the fix below): 158,757 synapses added,
1,187 (0.7%) whose partner had no counterpart and stayed on the original side. The traced right C/E cells stay in the
brain but are no longer driven by wind; right wind input goes to the copies only.

## Fixed settings
As docs/tracks/walkmode-groups-PLAN.md: male map current defaults, 24 h hunger, measured ORN 8 Hz resting, measured
decoder (gain 4), walking mode ON 177 Hz x 2 mV on both DNa02, smell 0.044, 4 s, 20 ms steps, from rest. Wind gain
15 (owner-approved value), per active cell 15/sqrt(2). Per-cell input scaled C x 22/46, E x 110/157 on BOTH antennae,
giving the same summed inputs as the walkmode-groups test (E 1167 Hz, C 233 Hz per antenna), where no arm was
floor-limited (full per-cell input silenced the turn cells in walkmode-gain). Seeds 157-168 (n = 12; new development
seeds; held-out 24100-24111 untouched). 96 trials, 2 workers; one repeat per worker must be identical.
Arms per seed (8, same names as walkmode-groups): off; E_left only; E_right (mirrored) only; C_left only; C_right
(mirrored) only; matched_left = wind from the left (C_left + E_right mirrored); matched_right = wind from the right
(C_right mirrored + E_left); matched_front (E_left + E_right mirrored).
Each comparison is one arm vs wind off; mirror pairs E_left/E_right, C_left/C_right, left/right wind.
Across tests, the only change from walkmode-groups is the mirrored right antenna (different seeds; not paired).

## Measures
As walkmode-groups: per-seed shift = yaw(arm) - yaw(off) (deg/s, + = left); DNa02 L/R Hz and shifts; brake; MDN and
DNpe023 spikes per side; S_E = shift(E_left) + shift(E_right); H = (yaw(matched_left) - yaw(matched_right)) / 2.
Pairing nominal; "beyond SD" = |mean| > SD of the 12 per-seed values; directional claims need >= 9/12 same sign.
"Within SD" is a null result, not equivalence.

## Input checks (rule 4)
(a) Driven groups' spikes per cell exceed wind off (mean > SD); undriven groups within wind off + SD. (b) Wind off
DNa02 L and R each 15-25 Hz, |L-R| < 5 Hz. (c) The scorer asserts seeds 157-168, 8 arms per seed, equal manifest and
weights across workers, 203 mirrored copies, and the planned input totals. If (a) or (b) fails: every prediction
"not readable". Arms with either DNa02 mean < 5 Hz are "floor-limited" and their predictions are not scored.

## Predictions, each beyond SD and >= 9/12 seeds
M1: E_right (mirrored) alone shifts yaw LEFT (> 0); counts against: within SD ("fails (within noise)") or rightward.
    E_left alone shifts yaw right (< 0) (replication of walkmode-groups).
M2: E groups mirror: S_E within SD, given at least one E shift beyond SD ("uninformative" otherwise).
M3: wind from the left shifts yaw left (> 0); wind from the right shifts yaw right (< 0).
M4 (descriptive): H > 0 beyond SD; mean compared with the 20 deg/s bar.
Verdict: "mirroring restores two-sided steering (held still)" if M1 (both), M2 mirror and M3 (both) hold;
"counts against: mirrored right antenna does not steer" if the E_right part of M1 counts against; otherwise "partial".

## Cannot show
Whether the real right antenna is wired like the left (mirroring assumes it); anything in a walking fly; whether
mirroring is better than other completions (e.g. female-map sensors); effects of the copies' kept same-side partners
(0.7%); a left wind cell's partner among the traced RIGHT wind cells maps to the left originals, not to the
copies (only matters for cross-midline JO-to-JO edges, likely tiny); other gains, smell levels, rear wind; real JO-E rates in 150 mm/s air (unverified). Mirrored arms differ from
walkmode-groups in seeds, so cross-test differences are descriptive.

## Plan review (2026-12-08 04:20 PT, independent agent, before any scored trial)
OK to run after fixes. A unit test written tonight (tests/test_malecns_mirror_antenna_wind.py) found that edges
between two copied wind cells were added twice; fixed (input loop skips edges from another copied cell), reviewer
confirmed on a synthetic table; smoke re-run (158,757 synapses added, was 163,167 with the bug). Option off by default
leaves model() and make_wind_sense unchanged. Runner docstring corrected (seeds 157-168, both antennae scaled).
Cross-midline JO-to-JO mapping caveat added to "Cannot show".

## Result (2026-12-08 04:50 PT): NOT READABLE by the registered rule
runs/walkmode-mirror/score.json. Input check (b) failed: wind-off DNa02 right 14.5 Hz (rule 15-25; left 16.4). All
other checks pass; repeats identical. Per the plan every prediction is "not readable". No rerun (a rerun after seeing
the result would be a deviation; see Observation for why a rerun of this design would not settle D-FLY-6 anyway).

### Observation, not a test (descriptive numbers from the unreadable run; independent review 05:00: numbers recomputed, score byte-identical, wording corrected)
- Shift from wind off, deg/s, mean (SD), seeds + / -: E_left -25.1 (11.7) 0/12; E_right (mirrored) -0.6 (10.0) 6/6;
  C_left -2.7 (9.7); C_right (mirrored) -2.0 (7.1); wind from the left +0.9 (14.1) 6/6; from the right -27.9 (13.2)
  0/12; front -15.7 (12.2). In this unreadable run the mirrored right antenna showed no shift beyond SD; the pattern
  repeats walkmode-groups.
- Where it breaks (scripts/mirror_break_trace.py, runs/walkmode-mirror/mirror_break.csv): E_left excites AMMC003 and
  PS059 (an inhibitor onto DNa02) on the left; the mirrored copies leave the right AMMC003 silent and lower PS059.
  Per cell: one left AMMC003 cell (body 521009) accounts for all of the extra left AMMC003 spikes (+84 per 4 s;
  spike counts only, no silencing arm, its place on the path to DNa02 not shown); the mirror
  rule splits each left connection evenly over all same-group right cells (3 AMMC003 in group 29617), and none of
  them fires: the three right AMMC003 cells of group 29617 stay at 0 (right AMMC003 cells overall +1.8). PS059 under
  E_left: L +29/+30, R +12/+13; under mirrored E_right: R -11/-10, L -9/-11. Mirrored E_right drives the left
  AMMC003 521009 by +8.6.
- Hypothesis from one cell type (AMMC003), untested: even-split mirroring may dilute a strong one-cell link below
  threshold. Not ruled out: a missing or incorrect counterpart mapping, the kept same-side partners (0.7%), and the
  genuine absence of the right-side cell. A sufficiently large unsplit right-side input was not tried.
- Cannot show (review): why the mirror fails (one cell type, no isolating arm such as an unsplit copy); whether a
  real right antenna would steer; anything in a walking fly; anything beyond seeds 157-168.
