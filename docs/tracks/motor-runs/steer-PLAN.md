# Pre-registration: measured steering mapping, direct DNa02 stimulation in the closed-loop body

Written 2026-11-28 before any trial of this test ran. Code: `src/fly_reembodiment/motor.py`
(`MeasuredSteeringReadout`), `scripts/motor_steer_test.py`. Config key: `motor_mapping = "measured"`.

## Question
Does the brain's steering output, through the measured DNa02/DNa01 -> yaw-rate relation
(Rayshubskiy et al. eLife 102230: DNa02 about 4 (deg/s) per (spike/s) per neuron, 7 for the
right-left difference, 150 ms lag; gains read by eye from Figs 2D and 3C, UNVERIFIED +-30 %) and the
body's calibrated drive range (yaw = 199 deg/s x (outer - inner drive), fitted to the five calibration
points, residual <= 17 deg/s; inner drive limited to -0.4), turn the FlyGym body at the speeds and
with the time course the relation predicts, including real-saccade speeds (> 200 deg/s, about 15 deg in
~100 ms; Geurten et al. 2014) for big DNa02 asymmetries? There is no separate turning rule: the
only things between the neurons and the legs are the measured gain, the lag/kernels and the body
calibration.

## Method
Whole brain (fast engine, the walking runs' brain edits: balance, ipsilateral boost, AL cut, receptor
factor 0.16, one-sided connections dropped), no odor (food 300 mm away). `dn_drive_hz = 0`; instead a
forced resting rate of 40 Hz (hand-set; real DNa02 mean while walking about 30-60 spikes/s, read by eye
from Rayshubskiy Fig. 3F, UNVERIFIED) on all four DNa01/DNa02, the whole run. From t = 1.2 s to 2.6 s the
left DNa02 (or the named neuron) is forced to the rate below. Run 3.4 s, 20 ms coupling.
Arms (rate during stimulus), 3 seeds each (910, 911, 912):

| arm | forced during stimulus | predicted steady yaw (deg/s, left +) |
|---|---|---|
| none | nothing extra (control) | 0 |
| L25 | left DNa02 65 Hz | 100 (4 x 25) |
| L50 | left DNa02 90 Hz | 199 (4 x 50 = 200, body 199) |
| L100 | left DNa02 140 Hz | 279 (request 400, capped by inner drive -0.4) |
| seesaw | left DNa02 90 Hz, right DNa02 0 Hz | 279 (request 360, capped) |
| oDN1 | both oDN1 (DNg97) 100 Hz (control neuron) | 0 |
| L50scrambled | as L50, connectome scrambled (`shuffled_seed = 1`) | 199 |

Measures per trial from the body's yaw: steady yaw rate = mean over t in [1.9, 2.6] s minus the same
before the stimulus (t in [0.6, 1.2] s); heading change in the first 400 ms after onset; time to 15 deg of
heading change.

## Pass rules (all set now; no changes after seeing results)
- R1 Dose: mean (over seeds) steady yaw of L25, L50, L100, seesaw each within the larger of 30 % or
  30 deg/s of the prediction.
- R2 Monotone: none + 30 <= L25, L25 + 30 <= L50, L50 + 30 <= L100 (mean steady yaw, deg/s).
- R3 Saccade speed: L100 and seesaw each exceed 200 deg/s steady in at least 2 of 3 seeds.
- R4 Controls: mean |steady yaw| < 30 deg/s for none and oDN1; L50scrambled meets R1's band for L50.
- R5 Time course: L100 and seesaw each reach 15 deg of heading change within 400 ms of onset in at
  least 2 of 3 seeds (neural lag 150 ms + body response; real saccades reach about 15 deg in 40-120 ms
  of the turn itself).
Verdict: MET only if R1-R5 all hold; otherwise NOT MET with the rule that failed.

## Not claimed
The test forces DNs directly, so it checks the mapping and the body, not how the brain makes DNa02 fire.
The gains are read from figures. The body-calibration constant comes from a table supplied by the
lead, not re-measured here.

## Result (v1, judged once, 2026-11-28; runs/motor-steer/summary_v1.json)
Mean steady yaw rate (stimulus minus before, deg/s, 3 seeds): none 10, L25 103 (predicted 100), L50 163
(199), L100 226 (279), seesaw 183 (279), oDN1 control -1, L50scrambled 163 (identical to L50, see below).
- R1 dose: L25 yes, L50 yes (163 vs 199, band 139-259), L100 yes (226 vs 279, band 195-363), seesaw NO (183 vs
  279, band 195-363).
- R2 monotone: yes. R3 saccade > 200 deg/s in 2 of 3 seeds: L100 yes (just), seesaw NO. R4 controls: all yes.
  R5 15 deg within 400 ms of onset: L100 yes, seesaw yes.
- VERDICT: NOT MET (R1 seesaw, R3 seesaw).
What the numbers say (after the verdict, not used to change any rule): the neuron-to-request half
works: the yaw the measured mapping requests during the stimulus was 84-195 (L25), 195-271 (L50), 398-489
(L100) and 279-392 (seesaw) deg/s, as the gains predict. What the legs then give is smaller at big
requests: the 199 deg/s per drive unit fit is linear, but the body's turn saturates near 240 deg/s (the
lead's table: 239 at drive difference 1.12 and 234 at 1.2), so the cap I predicted (279) was too high, and
single trials vary a lot (seesaw 98, 292 and 158 deg/s) because forced Poisson spikes in 20 ms bins make
the requested yaw noisy (a one-spike bin is 50 Hz). L50scrambled equals L50 exactly: the DNs are forced, so
the connectome never enters; that arm only shows the readout does not depend on it and tests nothing more.
