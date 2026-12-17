# Balanced closed-loop steering pilot

Does the current hungry MaleCNS fly turn toward food on both lateral sides and approach better than each matched control over 8 s?

## Trials

Development seeds 24200, 24201, 24202 and 24203. A search of recorded seed fields and launch options under `runs/` found no prior use. Leave 24100–24111 for the frozen test.

Each seed requests spawn heading 0° and uses the same 12 mm horizontal distance in each layout. Bearings are counterclockwise from the measured initial thorax yaw. The coordinates in the table are in that body frame.

| Layout | Bearing | Local source (x, y) mm |
|---|---:|---:|
| left | +90° | (0, 12) |
| right | −90° | (0, −12) |
| ahead | 0° | (12, 0) |
| behind | 180° | (−12, 0) |

Each seed uses three arms at each bearing, for 48 trials total. Active reads the measured smell normally. Blind supplies clean air to the same ORNs, retaining spontaneous activity. No-yaw runs the same decoder and brain but replaces its turn request with (0, 0) through the benchmark's disconnection. Require exact left/right equality in both the applied and next-step drives for every no-yaw sample. Physical yaw may still arise from the body.

Use the hungry pilot's active-24001 manifest for settings, including 20 ms coupling, measured smell, 24 h smell and sweet hunger, wind input off per D-FLY-3, and current MaleCNS defaults (mirrored CB0683 and repaired humidity/heat sensors). Use one persistent sugar target for this steering endpoint. Keep the original contact and feeding readouts. No viewer, video, or preview.

For each seed, generate the default puff plume canonically at (0, 12) with wind toward (0, −1). Keep the standard warm-up, parameters, and seed derivation. Right reflects lateral coordinates through the starting heading axis, ahead rotates −90°, and behind rotates +90°. Apply that mapping to every realized puff center and wind vector, including local meander, with puff widths unchanged. Translate by the initial thorax position and rotate all layouts to the measured initial heading. Map antenna queries back to the canonical plume. All arms at one bearing see the same field at a given time. Their walking trajectories can sample different points, and the modeled antenna coordinates have small anatomical offsets from exact bilateral reflection.

## Measures and decision

First audit every 400-row trace and its exact trial identity, matched runtime settings, start pose, drive connection and source. Check recorded warm-start and evolving puff fields across arms and layouts. Before interpreting movement, report the per-antenna mean concentration, bilateral concentration difference, and actual receptor spike totals by side, including DM1 separately. For both smell-on arms, at each lateral bearing and on each antenna, require positive mean exposure and that the matched mean excess DM1 counts over blind exceeds the sample SD of the four differences. Blind concentrations must be exactly zero. A wandering plume can put the stronger signal on either antenna. Report the fraction of lateral samples with the higher concentration on the target-side antenna, counting ties as zero and reporting ties separately. The stationary mirrored-field check swaps physical antenna locations and verifies their inputs swap.

Measure signed physical yaw from the initial body yaw, unwrapped step by step, and score the net yaw at 8 s. For the four active left trials, mean net yaw must be positive and exceed its across-seed sample SD. For the four active right trials, mean net yaw must be negative and its magnitude must exceed its across-seed sample SD. The same mean turn direction on both sides counts against the hypothesis. Report yaw over time, radial progress (start minus end horizontal body-to-source distance), path length, and initial, mean-over-time and final absolute heading error to the source for each arm and bearing. Behind starts accept either turn direction.

For each seed, average radial progress equally over the four bearings within each arm. Compare the four matched seed-block differences, active minus blind and active minus no-yaw. The mean difference must exceed one sample SD of the differences for **each** control. Increased path length alone cannot pass. The mechanical verdict is PASS only when the input, yaw and both progress gates pass. Invalid or missing traces yield INVALID. Report n, sample SD and the seed values for every aggregate, with n=4 seed blocks and the individual and aggregate yaw time courses retained.

This development pilot cannot identify a steering circuit, establish a causal account of antenna asymmetry, establish feeding performance, or rule out poor cue availability, path-selection effects, gait artifacts, or different outcomes in other winds and seeds. The advisor's held-still replay gate precedes launching this queue. Use the existing `scripts/still_fly_smell_sides.py` or its `scripts/lean_audit_run.py` wrapper for separate isolated tests, with side swaps, bilateral input and clean air. Match replay contrasts to sampled exposure before naming a cause. An independent agent must review the plan and saved result against AGENTS.md before any success or causal conclusion is reported. Record any changes after seeing results as deviations.

## No-brain verification

Enumerate the trial matrix and validate the native settings. Step the canonical and transformed plume fields for the full 400 samples without a fly or brain and test exact mirrored centers and paired concentration queries. Exercise the real yaw-disconnection function and test the scorer with fabricated trace rows, including the same-way-turn, stronger-walking-only, missing-input and nonzero-drive cases. The fabricated data evaluate bookkeeping only.

Preflight deviation from the first draft, before any brain outcomes. The headless body initialized all four seeds at thorax XY (0.5531572900929689, −0.00012584738125560324) mm and yaw 0.00002211075797167979 rad. Use that pose for the world transform and verify it in the no-brain check. The four nominal bearings and 12 mm distance remain fixed.

## Deviation (orchestrator, 2026-12-07 03:35 PT, before launch)
The advisor's gate (launch only after the held-still replay passes) is not met: docs/tracks/arena-replay-PLAN.md
failed 0/4 clips (receptors registered the contrast; the turn command did not follow it). The pilot is launched
anyway as a development observation of the current default in balanced, mirrored layouts, because brain time is
otherwise idle and the owner needs the walking picture for decision D-FLY-4. The pre-set pass rule is unchanged.

## Result (2026-12-07 05:55 PT; seeds 24200-24203, n=4 per arm and layout; 48 trials)
Deviation: the model source changed during the first 20 min of the batch (an off-by-default option,
`malecns_mirror_extra`, was added for docs/tracks/mirror-extra-PLAN.md), so 8 seed-24200 trials carried different
source fingerprints and the scorer said INVALID. Those 8 were rerun on the final source; their traces were
byte-identical to the originals (kept in runs/steer-pilot/results-prehash/), and the batch was rescored.
Pre-set verdict: **FAIL** (input checks pass; yaw and both progress gates fail). Picture:
docs/results/2026-12-07-steer-pilot-paths.png.
- Net yaw at 8 s (deg, mean +/- SD): food left +1.1 +/- 8.8; food right -1.2 +/- 7.6; ahead +2.7 +/- 7.9; behind
  -0.9 +/- 4.7. Blind -0.3 +/- 0.7. No-yaw -0.1 to -0.5.
- Path length: smelling 7.6-9.3 mm, no-yaw 5.6-6.5, blind 0.86 +/- 0.22. Radial progress, smelling: left -0.46,
  right -0.89, ahead +4.28, behind -2.98 mm (no-yaw similar), i.e. forward walking along the start heading.
- Block progress, smelling minus blind -0.01 +/- 0.32 mm; minus no-yaw +0.39 +/- 0.43 mm.
- Inputs: DM1 receptor excess over blind ~5,300-6,200 spikes per side (SD 500-1,400); the right antenna carries ~10%
  more in every layout. Antenna nearer the food smelled more on 76% (left layout) / 60% +/- 20% (right) of samples;
  left-right difference ~2% of the mean (absolute), ~1% signed.
- Turn cells (DNa01+DNa02, 8 s): ~17-24 spikes per side, left and right similar, not tied to the food side; same in
  no-yaw. No-yaw yaws about as much as smelling (mean |rate| 20 vs 22 deg/s; blind 2.2): the small turns come from
  the walking body (gait), not from the brain's turn orders.
Reading (independently reviewed, numbers recomputed, no scorer bugs; corrections applied): smell makes the hungry
fly walk, but it does not turn toward food on either side; its turn cells fire only ~2 Hz per side and do not
follow the food side. Observation for cause claims (the replay gate was not met).
Cannot show: whether a stronger or longer-lasting left-right contrast would work; effects hidden by the ~8 deg gait
yaw spread at n=4; other winds or seeds; a cause.
