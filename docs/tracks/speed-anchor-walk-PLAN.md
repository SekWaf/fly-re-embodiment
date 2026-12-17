# Speed anchored to Roadrunner, then the walking food test - PLAN (2026-12-10 12:30 PT, orchestrator draft)

Decision: D-FLY-10 option A, owner 2026-12-10 12:16 ("A: anchor to Roadrunner"): one-time anchor of the speed number
from measurements, fixed and labelled "owner-approved anchor" before any food test, never retuned afterwards.

## Why
The brain's walking command is decoded as `forward = base_drive x min(ceiling, command_hz / span_hz)` (native
WalkingCommandReadout, src/fly_reembodiment/motor.py; command_hz = 0.2 s low-pass of the mean rate of DNg100 and DNg97,
both sides), then mapped through the body's measured drive-to-speed curve. span_hz = 25 is hand-set and the body curve
stops at 2.62 mm/s (drive 0.213); above it the raw drive passes through uncalibrated. With it, the woken brain asks for
under 1 mm/s (docs/tracks/rrn-rest-PLAN.md Result). Hungry real flies walk about 6-8 mm/s.

Measurements used (UNVERIFIED beyond what the cited reports say):
- Roadrunner walking rate 11.8 +- 0.7 spikes/s (mean +- SEM, 13 cells, 13 female flies; Dallmann et al. 2026 bioRxiv
  2026.01.04.697356, Fig. 4b-e) - runs/orchestra/r6/answer-W-dnrates.md.
- Roadrunner resting rate about 6 spikes/s (same source).
- Hungry fly walking speed 7 mm/s, the middle of 6-8 mm/s (Alvarez-Salvado et al. 2018 eLife, Fig. 1F) -
  runs/orchestra/r6/answer-V-forward.md. Owner-approved anchor speed.

## Stage A - body drive-to-speed curve (engineering measurement, simulated body only, no brain)
Food-free, same body and settings as the leg-loop native runs. Fixed bilateral forward drive (no turn) at 0, 0.025,
0.05, ..., 0.30, then 0.35, 0.40, 0.43; 3 seeds each (same seeds as the existing curve if recorded, else 1, 2, 3);
4 s per run; speed = horizontal thorax path length over 1-4 s divided by 3 s. Report mean +- SD per drive. The new
curve = the existing points up to 0.2128 plus the new points above, truncated at the first drive where mean speed stops
increasing. Its last point (D_end, S_end) bounds the anchored range. If S_end < 7 mm/s, STOP and report (the body cannot
reach the anchor speed; owner decision needed).

## Stage B - anchor measurement (held still, brain only)
Same held-still assay as docs/tracks/rrn-rest-PLAN.md (runs/rrn-rest/run.py logic, manifest
runs/hungry-pilot/active-24001/manifest.json): Roadrunner `resting_firing` at 11.8 Hz on both cells (this stage only: it
stands in for the measured walking rate to read the model's command at that rate; it is not used in Stage C), no smell,
2 s from restored state, seeds 61045001-61045008. Input check: each Roadrunner cell 9.4-14.2 Hz mean over the 8 seeds
(+-20%). C_anchor = mean over seeds of the four-cell mean rate (Hz) over the 2 s window; report n, SD and each seed.

## Anchor (computed mechanically, frozen before Stage C)
- Speed asked for = 7.0 mm/s x command_hz / C_anchor, i.e. span_hz = (S_end / D_end) x base_drive x C_anchor / 7.0
  (base_drive 0.43 from the manifest), and speed_ceiling = D_end / base_drive (so the request never leaves the measured
  body curve; top speed S_end). native_forward_curve = the Stage A curve.
- Written by a script to runs/speed-anchor/anchor.json with all inputs and provenance "owner-approved anchor
  (D-FLY-10 A, 2026-12-10)"; never edited by hand; pinned before Stage C. No other setting changes.

## Stage C - walking food test (test)
Design, layouts, plume, gates and pass rules exactly as docs/tracks/steer-pilot-PLAN.md and the leg-loop additions
(docs/tracks/leg-loop-PLAN.md: leg input gate, odor input gate, DNa02 while walking), with these settings in every arm:
leg sensing on (borrowed touch scale, unchanged), Roadrunner resting firing 6 Hz on both cells (measured rest), and the
anchor above.
- Arms (one factor each against active): `active`; `blind` (clean air to the same receptors, spontaneous activity kept);
  `no_yaw` (turn request replaced by zero, as in the steer pilot).
- Seeds 24208, 24209, 24210, 24211 (fresh development seeds; check no prior use); food left, right, ahead, behind at
  12 mm; 8 s; 48 trials. Reserved final seeds 24100-24111 untouched.
- Extra input gate: Roadrunner 4.69-7.44 Hz mean per cell over each arm's 16 trials.
- Pass rules (unchanged from the steer pilot): yaw - active food-left mean net yaw at 8 s positive and larger than its
  SD, food-right negative and larger than its SD; progress - per-seed block radial progress, active minus blind and
  active minus no_yaw, mean larger than the SD of the four differences, for each control. PASS only if all input gates,
  yaw and both progress gates pass. Same-sign yaw at both sides counts against.
- Descriptive: walking speed (mean, and time above 1 mm/s) against 6-8 mm/s; command_hz; DNa02 while walking vs the
  19.9 Hz benchmark; mouth-on-sugar contacts ~~(meal = labellum tip on sugar, checked on frames)~~ (replaced, see Pre-run deviations); path picture of all 48
  trials; one median active trial as a clip (frames checked for motion before sending).

## What it cannot show
The anchor is a chosen mapping, not a measured spike-to-speed number: a real fly's DNg100/DNg97 rates during walking
are UNVERIFIED, Roadrunner was measured in tethered females and the model is male, and the linear form and ceiling are
assumptions. ~~A PASS shows that this configured model fly steers toward food in this plume, not that it does so for the
real reason~~ (replaced, see Pre-run deviations); a FAIL does not say which part fails. Development seeds only; other winds, distances and held-out seeds
untested. Roadrunner resting firing and the anchor are both on in every arm, so the test does not separate their
contributions.

## Review
An independent agent reviews this plan and the build before Stage A runs, and the results before anything reaches the
owner. Changes after seeing any Stage C result are deviations.

## Builder notes

- The old manifest curve comes from `runs/brain-feeding/native-continuation/calibrate_small_gait_commands.py`, `small-gait-command-envelope.json`, `forward_gait_calibration.py`, and the BDN2 reference in `sapkal-fig3-walking-summary.json`. The original food-free sweep used a single seed (0), 20 ms coupling and 1.2 s trials with reflected strides, head aim and the anatomical proboscis hinge. The fit divided signed forward displacement in the last 0.6 s by 0.6 s, subtracted the zero-drive rate, made the speeds monotonic and interpolated the endpoint to 2.616779534 mm/s at drive 0.212769406. Independent review reproduced both stored arrays exactly.
- Stage A preserves those old points. It uses the specified 1, 2, 3 fallback because the old sweep did not record a three-seed set. New speeds use the registered thorax path metric over 1 to 4 s, sampled every 20 ms, without subtracting a zero-drive rate. The Stage A smoke used seed 1. The native controller received (0.43, 0.43) and all six CPG target amplitudes were 0.43 throughout the 0.2 s. Horizontal net displacement was 0.9015 mm. This was a drive-path observation.
- Stage B imports `runs/rrn-rest/run.py` and counts raw spikes from restored state with clean air and spontaneous odor-receptor activity retained. The frozen anchor uses that four-cell mean across the eight seeds. The queue checks the Stage A speed floor before Stage B, then checks the Stage B Roadrunner rates before writing `results/anchor.json`. It writes a byte-identical copy at the plan's `runs/speed-anchor/anchor.json` path. Both receive SHA-256 sidecars before Stage C.
- Stage C seeds 24208-24211 had no preceding trial seed or launch record in the searched repository manifests, scripts, plans, and run names. Every arm uses leg sensing and 6 Hz Roadrunner resting firing. The scorer retains direct odor exposure and DM1 activity checks for no-yaw and the steer-pilot matched DM1 excess over blind for both smell-on arms.
- **Pre-run deviation required by the three-arm design.** The leg-loop matched spike excess against `legs_off_active` cannot be scored with all three arms legs-on. Encoder replay must match per class and side in every 20 ms window. Hook, club, and touch must have positive replayed drive in all seeds and positive coincident spike counts in at least three of four seeds, by arm, bearing, class, and side. Claw is audited without a recruitment threshold. This preserves a delivery check. It cannot establish recruitment above spontaneous activity. Independent review accepted this as a weaker check with that limit stated. An input-gate failure yields FAIL with behavior unreadable. Missing or invalid trial data yield INVALID.
- Stage C computes a 48-path panel and a half-speed pose replay of the active trial closest to the median radial progress. The replay aligns input-time contact with the pre-step pose. Visual review of actual contact frames and of the median clip remains with the orchestrator after the registered trials.
- The engineering smokes used a separate `SMOKE` anchor, seed 24390 and the left bearing. They ran sequentially behind shared slots with headroom at acquisition of 23.10, 23.66, and 26.40 GiB. Each saved 10 rows with command rate, mapped forward request, bilateral Roadrunner spikes, labellum contact, and pose. Blind exposure was zero and both no-yaw drives were exactly bilateral. Full runner wall seconds per simulated second were 433.17 active, 272.44 blind, and 248.11 no-yaw, including initialization and diagnostics. The saved no-yaw pose replay had 11 decoded frames and 10 image changes. These smokes are engineering observations and do not test input-rate gates or behavior.
- Stage A, Stage B, and Stage C registered runs are reserved for the orchestrator. `bash runs/speed-anchor/queue.sh --check` verifies pins and runs no-brain checks. Use `bash runs/speed-anchor/queue.sh` for a new run and `bash runs/speed-anchor/queue.sh --resume` for the same pinned queue after interruption.

## Pre-run deviations (decided by independent reviewer AG, 2026-12-10)

- Fix 3. “Report each trial’s fraction of windows with `command_hz_exact >= C_anchor * S_end / 7`, with four seed values and sample SD per arm and bearing. For Roadrunner, retain the 16-trial gate and also report the four within-seed bearing means and their sample SD.”
- Fix 4. “Active yaw follows the two lateral bearings and active radial progress exceeds both controls under the registered contrasts. Report absolute active progress across the four seed blocks.”
  “Report frame-verified mouth-on-sugar contacts. Calling a contact a meal also requires the brain’s feeding command at the corresponding time.”
- Fixes 1, 2 and 5 implement the existing plan. Count spikes during positive leg drive, replay
  the forward command to the legs, require the canonical pinned anchor and score nonzero blind
  exposure as a failed input gate.

## SHA-256 pins

The plan hash covers the exact bytes before this heading, including the preceding blank line. Script hashes cover the complete files.

- Plan body `0ad7220243977dca6f829a6059a4fa04f8ab8ac969b4d2c8e0eff1bcfaa54131`
- `runs/speed-anchor/anchor.py` `ba6424771fcb2c20c2a36c0821aa5bcf502f56931a01c5eafce48206b3410c2d`
- `runs/speed-anchor/anchor_hold.py` `dd8131d194bfb23e7b2241a57cdcf1fc8bd5f9738fd0b905ff627ac36219cd3f`
- `runs/speed-anchor/body_curve.py` `07055354cb9e1bc08c2da41d11a214db128f594d04c19072764071073da63c27`
- `runs/speed-anchor/queue.sh` `2fcfccbfb0e1e7e9f700cc9919a0cc704bb15b81d75b0659da0f2fff47088656`
- `runs/speed-anchor/queue_runner.py` `f3fc8bda013d5a62aca2667a4c83e7012304eef8aa6c42c238724683e7f9e491`
- `runs/speed-anchor/score.py` `fdbc9cf74304db3f4e9995fe1dcedf7f32180945458fd25047b1fdb93ddac3ab`
- `runs/speed-anchor/support.py` `3efa115f2137eed3b09273ccadc66a7e0a0be3660d12c0563e84dee2d379ed30`
- `runs/speed-anchor/test_speed_anchor.py` `0a56fe2eb74572fc8f69e6dc2c1e023e02ae8bf5052a280be83cacf0a3758ef1`
- `runs/speed-anchor/visuals.py` `697ce52ab2c8c64e934d2e2b1b443ced814df94ef9ae6c93616a5e83cf1e20f9`
- `runs/speed-anchor/walk.py` `8a88433a553c07ab204b7803735eb508b7695d7ae9a77a84bf51f6540d18932b`

## Result (2026-12-10, development seeds 24208–24211; independent review (helper AI, Astra 6.2 high))

**FAIL.** All registered odor, leg-delivery and Roadrunner gates passed. Both yaw gates and both progress gates failed. Values below are mean ± sample SD across four matched seeds unless specified.

Active flies turned left with food on either side. Net yaw at 8 s was +19.47 ± 24.19° with food left and +18.17 ± 14.51° with food right. Active progress averaged −9.05 ± 5.35 mm across bearings. Active minus blind was +5.23 ± 5.43 mm. Active minus no-yaw was −1.03 ± 3.59 mm.

At drives 0 and 0.025, Stage A measured 0.068 ± 0.014 and 0.219 ± 0.029 mm/s (n=3 each). The frozen curve retained the original baseline-subtracted forward speeds, 0 and 0.0037 mm/s (one seed). This affects low-speed interpretation. The anchor uses the unchanged endpoint, 7.115 ± 0.002 mm/s at drive 0.43 (n=3).

Stage B command averaged 6.30 ± 1.99 Hz (n=8). Seed 61045003 gave 2.00 Hz. Its left Roadrunner was inside the gate at 12.5 Hz and its right was below at 6.0 Hz. Both registered eight-seed means passed, 11.13 ± 3.36 and 10.69 ± 3.21 Hz.

Stage C Roadrunner stayed near rest. Active left/right rates were 5.41 ± 0.32 and 5.83 ± 0.51 Hz (n=16 trials each), below the 11.8 Hz anchor setting. Active command averaged 2.55 ± 0.60 Hz, requested speed 2.66 ± 0.60 mm/s and actual speed 2.92 ± 0.57 mm/s. Requests reached the ceiling in 9.20 ± 4.05% of windows.

At release, target-side odor was 13.3 ± 11.2% stronger at either lateral bearing. Over active trials it was 2.49 ± 1.21% stronger with food left and 1.46 ± 1.06% weaker with food right. Right receptor totals exceeded left by 49.4 ± 1.2% and 48.6 ± 1.0%, respectively. Odor reached both sides. Receptor totals did not reverse with food side. Finer timing cues remain possible.

Blind yaw and speed matched across left, right and behind. Three ahead trajectories diverged after foot contact. Only ahead trials had mouth-on-sugar frames. Feeding commands coincided with 172/173 active, 206/208 blind and 326/328 no-yaw contact frames, spanning two trials per arm.

These development trials cannot identify the cause of failed steering, separate the anchor from resting drive, establish leg recruitment above spontaneous firing, or predict held-out performance.

Picture: docs/results/2026-12-10-speed-anchor-walking-food-test.png (scripts/speed_anchor_walk_png.py). Score check: helper AI recomputed all 48 traces independently, scores correct (runs/orchestra/r6/answer-AI-anchorresult.md).

### Post-result observation (orchestrator, NOT a test)
The smell-blocked arm drifts left as much as the smell-on arm (blind +41.5 +- 48.8 deg), so the leftward drift is the brain's own lean, not a smell response. The right antenna's receptor totals exceed the left's by ~49% whatever the food side; the cause (cell counts per side, mirrored cells, or the encoder) is not yet checked.
