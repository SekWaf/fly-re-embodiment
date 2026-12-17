# Right-copied walking food test PLAN (2026-12-10, owner "Walking test, right-copied")

## Question

If both antennae carry the right antenna's smell cells (the lean-trace diagnostic `swapL`, which
removed the held-still right lean: 132 ± 9 vs 127 ± 14 relay spikes), does the walking hungry fly
turn toward food and make progress toward it? This is an **observation with a diagnostic brain**,
not a model change: the left antenna's own traced cells are silenced and replaced by mirrored
copies of the right antenna's cells (`malecns_mirror_all_orns = "left"`).

## Design

Exactly the speed-anchor Stage C (docs/tracks/speed-anchor-walk-PLAN.md): arms active / blind /
no_yaw, seeds 24208-24211, food left / right / ahead / behind at 12 mm, 8 s, 48 trials, anchor.json
unchanged, leg sensing on, Roadrunner 6 Hz resting firing, same gates, scorer and frozen pass rules.
Only factor changed from that run: `malecns_mirror_all_orns = "left"`. The 2026-12-10 speed-anchor
FAIL run is the matched as-traced arm. Runner: `runs/right-copied-walk/` (copied from
runs/mirror-left-orns/ with that one config change; the 1 s as-traced equivalence gate is rerun
first because the source changed).

## Pass rules (frozen, unchanged)

Yaw: active food-left mean net yaw at 8 s positive and larger than its SD, food-right negative and
larger than its SD. Progress: per-seed radial progress, active minus blind and active minus no_yaw,
mean larger than the SD of the four differences, for each control. PASS only if all input gates,
yaw and both progress gates pass. Same-sign yaw at both sides counts against.

Descriptive: smell-cell spikes per side, speed, DNa02, mouth on sugar with the feeding command,
the median active trial's path and clip.

## What it cannot show

A PASS would show that balanced smell wiring lets this diagnostic fly steer, not that the real
male map does, and not why the left antenna is weaker (tracing or biology). A FAIL with balanced
smell input would say the smell lean is not the only blocker. Four seeds per arm; development
seeds only; one odor and plume.

## Review

One independent end-of-task check on the finished result (owner 2026-12-10).

## Result (2026-12-10 23:30; corrected after end-of-task review AN, 23:45)

Verdict under the frozen rules: **FAIL** (runs/right-copied-walk/results/walk/score.json): it failed the
turn-toward-food rule. Equivalence gate PASS (mirror off = saved speed-anchor trial, 50 identical rows, first
second of one trial only). All 16 odor, 96 leg and 6 Roadrunner input checks passed. Config differs from the
speed-anchor run only by malecns_mirror_all_orns="left" (and mirror_left_orns False); runtime source changed
by the mirror_all_orns build (malecns.py, foraging.py, orn.py, parts.py), covered only by that one-trial gate.

| Measure (mean ± sample SD) | Right-copied | As-traced (speed-anchor run) |
|---|---:|---:|
| Net yaw at 8 s, smell on, food left (n=4) | +15.9 ± 25.6° | +19.5 ± 24.2° |
| Net yaw at 8 s, smell on, food right (n=4) | +6.9 ± 29.4° | +18.2 ± 14.5° |
| Net yaw at 8 s, smell blocked, left/right (n=4, identical) | +55.6 ± 38.9° | +41.5 ± 48.8° |
| Walking speed, smell on, per-trial mean of windows > 1 mm/s (n=16) | 3.15 ± 0.32 mm/s | 3.55 ± 0.83 mm/s |
| Smell-cell spikes per run L / R, smell on, food left (n=4) | 95,099 ± 2,834 / 95,045 ± 2,385 | right 49.4 ± 1.2% higher |
| Food ahead, mouth on sugar with feeding command, smell on | 0 of 4 (blocked 2/4, no-turn 3/4) | 2 of 4 |

- Yaw rule fails: food-left mean smaller than its SD; food-right mean has the wrong sign. Progress: active
  minus blind +5.49 ± 3.16 mm (pass); active minus no-turn -2.05 ± 2.25 mm (fail).
- Per trial at 8 s (observation): food left +50.0, -12.0, +14.3, +11.3 deg; food right -2.7, +49.4, -0.8, -18.5 deg.
  6 of 8 ended turned toward the food side, mostly by a few degrees; n=4 per side and the spread are far too
  small to call this steering.
- Observation, not a test: at 1.00 s, net yaw was leftward in 8/8 smell-on lateral trials (+11.9 to +26.1 deg)
  and 2/8 smell-blocked (one seed, 24208, both sides). All 8 blocked traces also went positive at some moment
  before 1 s, so this is a difference at one time point, not proof that smell triggers a left turn. Food side
  did not control which antenna got odor; no mechanism is located.
- Odor side contrast (definitions): from each antenna's 8 s mean concentration, 0.29-3.93% left-higher in all
  8 smell-on lateral trials, for food on either side; mean of signed 20 ms contrasts -24.5% to +32.6%; absolute
  20 ms contrast 5-26% in 1,327 of 3,200 windows. The plume puffs, not the food side, set the sign.
- What this cannot show: why the fly does not use the side contrast; whether a real fly's contrast at 12 mm
  is similar. Needs a held-still assay with the right-copied brain (each antenna alone). Diagnostic brain only
  (left antenna's own cells silenced); not a proposed model change.
- Picture: docs/results/2026-12-10-right-copied-walking-food-test.png
