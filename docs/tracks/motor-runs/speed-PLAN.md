# Pre-registration: forward speed from the brain (Roadrunner stimulation)

Written 2026-11-28 before any trial of this test ran. Code: `src/fly_reembodiment/motor.py`
(`WalkingCommandReadout`), `scripts/motor_speed_test.py`. Config keys: `speed_mapping = "measured"`,
`speed_cell_types`, `command_rest_hz`, `speed_span_hz`.

## Background (identification, how sure)
- BPN (Bolt protocerebral neurons, Bidaye et al. 2020 Neuron 108:469, read in full on PMC): a cluster of
  about 8 cells per hemisphere (Bidaye) or ">30 neurons across the two hemispheres" (Dallmann et al.
  bioRxiv 2026.01.04.697356), cell bodies near the posterior superior margin, dendrites in the lateral
  protocerebrum, axons along the contralateral midline to the SEZ; stimulation 10-150 Hz raised walking
  duration and translational velocity but not angular velocity. NO annotation in the v783 table
  (cell_type, hemibrain_type, synonyms searched for "bolt"/"BPN": 0 hits). So BPN cannot be driven
  by name; no FlyWire type is claimed to be BPN.
- Closest named neuron: Roadrunner neurons (RRN) = FlyWire CB0257 (hemibrain CL249), one cholinergic
  pair, graded speed control, straight walking when activated unilaterally (Dallmann et al., read as
  summarised by the fetch tool: UNVERIFIED wording). Both neurons are in v783 (`720575940633362145`,
  `720575940639781027`). Dallmann et al. say RRN and BPN are different populations; RRN sits on top of the
  same layered circuit.
- P9 = DNp09 (annotation: DNp09 plus DNp71 whose hemibrain type is DNp09; two FlyWire types per side).
- Exploratory screen (runs/motor-screen, 1 seed, scratch, not pre-registered): with the walking-state
  background, RRN at 50/100/150 Hz does NOT raise P9 or oDN1 (P9 58-62 vs 61 Hz; oDN1 71-78 vs 80);
  it raises DNg100 (+30), DNge050 (+23), DNge018 (+20), DNge035, DNg13 (+20), DNa06, DNg75 at 150 Hz.
  So the command population read here is DNg100, DNge018 and DNge050 (picked from that screen, on seed 1;
  this test uses new seeds). They are not named in the literature as walking-speed neurons.

## Question
Does stimulating RRN raise the forward drive through the brain (RRN -> descending neurons ->
`WalkingCommandReadout`) and make the FlyGym body walk faster, while controls do not?

## Method
Whole brain (fast engine, the walking runs' brain edits), no odor (food 300 mm away), hand-made steering
and walking-state background 400 Hz x 2 mV on DNa01/DNa02 as in the walking runs. Forward drive =
1.0 x clip(1 + (mean rate of DNg100+DNge018+DNge050 - 0 Hz) / 25 Hz, 0.3, 1.5) (rest 0 Hz and span 25 Hz
read from the screen: hand-set; floor/ceiling hand-set, 1.5 is the body's maximum drive). From
t = 1.2 s to 2.8 s both RRN are forced to a rate. 3.4 s runs, seeds 920-922, arms: none, R50, R100, R150,
R150scrambled (connectome scrambled, `shuffled_seed = 1`).
Speed = path length per second of the body in a window; ratio = speed in [1.9, 2.8] s over speed in
[0.6, 1.2] s of the same run.

## Pass rules (set now, no changes after seeing results)
- S1: mean ratio of R150 >= 1.2 and at least 2 of 3 R150 seeds >= 1.15.
- S2: mean ratios strictly increase: none < R50 < R100 < R150.
- S3 controls: none's mean ratio in [0.85, 1.15]; R150scrambled mean ratio < 1.15 and at least 0.1 below
  R150's.
- S4: mean command-population rate in the window is at least 10 Hz higher in R150 than in none.
Verdict MET only if all hold.

## Not claimed
No published speed-per-spike number exists, so the gain is hand-set. The speed readout's population is
model-found, not the literature's (P9, oDN1 do not respond to RRN here). The ratio uses the body's
speed, which depends on its drive range (drive 1.0 to 1.5).

## Result (judged once, 2026-11-28; runs/motor-speed/summary_v1.json)
Mean speed ratio (window / own pre-window): none 0.98, R50 0.96, R100 1.26, R150 1.38, R150scrambled 0.96.
Speeds in mm/s (3 seeds): none 12-15 before and 13 during; R100 14-20 (ratio 1.18-1.31); R150 17.7-19.9
(ratio 1.19-1.49; forward drive 1.5, the body's maximum); R150scrambled 10.7-13.2. Command-population rate
in the window: none 0, R50 1.7, R100 10.4, R150 20.0, scrambled 0 Hz.
- S1 yes (1.38 mean; seeds 1.47, 1.49, 1.19). S3 yes (none 0.98; scrambled 0.96, 0.42 under R150).
  S4 yes (20 Hz). S2 NO: R50 (0.964) is below none (0.977), because RRN at 50 Hz raises the population by
  only 1.7 Hz (drive 1.02-1.11); the effect starts between 50 and 100 Hz.
- VERDICT: NOT MET (S2). The dose-response is a threshold, not a ramp; above it speed rises about 40-50 %
  at the body's maximum drive 1.5. The ceiling 1.5 and the 25 Hz span are hand-set, so the size of the rise
  is the body's drive range, not a measurement of real speed gain. Turning during RRN stimulation was not
  consistently biased (yaw -3, -61, +216 deg/s with the hand-made steering and its noise).
