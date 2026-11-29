# Track motor: the brain's output drives the body (steering and speed), 2026-11-28

Plain summary first, then sources, then each pre-registered test. Plans and numbers live in
`runs/motor-steer/PLAN.md`, `PLAN2.md`, `runs/motor-speed/PLAN.md` and their `summary*.json`
(main checkout, not committed); the key numbers are copied here. Code: `src/fly_reembodiment/motor.py`,
`scripts/motor_screen.py`, `scripts/motor_steer_test.py`, `scripts/motor_speed_test.py`,
`tests/test_motor.py`. Everything is opt-in; defaults are unchanged (loop parity below).

## Short answer
- **Steering:** `motor_mapping = "measured"` replaces the hand-made tanh decoder. DNa02 and DNa01
  left-minus-right firing become a yaw-rate request with the measured gains and 150 ms lag, and legs get
  that request through the body's own calibration (yaw = 199 deg/s per unit of outer-minus-inner drive).
  DNg13 is in, as the measured leg effect (opposite side's drive up), with no measured gain (default off).
  Direct stimulation of the left DNa02 turns the body in proportion (103, 163, 226 deg/s at +25, +50, +100
  Hz), controls stay near 0, 15 degrees of heading within 0.1-0.3 s. First pre-registered test (3 seeds):
  NOT MET (see-saw 183 deg/s against a predicted 279; the body gives about 80 % of the calibrated yaw and
  single trials scatter). Second plan (new seeds): MET, see "Steering: pre-registered tests".
- **Speed:** `speed_mapping = "measured"` makes forward drive come from descending neurons the model
  raises when the Roadrunner pair is stimulated, not from a fixed number. Stimulating RRN at 100-150 Hz
  raised speed 26-38 % (13 to 18-20 mm/s), controls flat; pre-registered test NOT MET on the strict
  ordering (50 Hz does nothing).
  BPN is NOT in the v783 annotation table; P9 and oDN1 do not respond to Roadrunner stimulation here.
- **Why smell lowers oDN1/P9 here:** the receptor input switches on GABAergic neurons (CB0580, CB0009,
  AOTU019, DNge054) that inhibit P9, oDN1 and DNa02 even at 20 Hz of receptor input. Wiring-derived,
  switch-like; whether it is real is open. Details below.

## Sources (what was read, how)
Read verbatim from the PDF text and figure images of the preprint file
(https://cdn.elifesciences.org/preprints/102230/elife-preprint-102230-v1.pdf, 4.2 MB):
- Rayshubskiy et al., eLife 102230, "Neural circuit mechanisms for steering control in walking
  Drosophila" (reviewed preprint v1, 2024; the earlier bioRxiv version was not fetched). Used: Results
  "Two descending neuron types that predict different features of steering", Figs 1E-F (filters), 2D
  (slopes), 3B-C (right-minus-left difference), 8 (optogenetics), Methods (filters, ball calibration).
  Numbers I could not get from text were read by eye from the figure images and are UNVERIFIED to about
  30 %: DNa02 slope about 4 and DNa01 about 1 (deg/s) per (spike/s) per neuron (Fig. 2D); about 7 for the
  right-minus-left DNa02 difference over +-100 spikes/s up to about 600 deg/s (Fig. 3C); filter peaks about
  130 ms (Fig. 1E). Verbatim text facts: the DNa02 filter is biphasic and larger, DNa01's monophasic;
  "we compared neural activity with behavior 150 ms later"; the right-left relation "was essentially linear
  through its entire dynamic range"; DNa01/DNa02 are "only weakly correlated with forward velocity".
  These are ball (treadmill) velocities of a tethered fly, which can exceed free-walking turns.
- Yang et al. 2024 (PMC12778575): fetched through the web tool, a summary, only the first 100,000 of 272,858
  characters: DNg13 depolarisation lengthens the strides of the contralateral legs (power and return
  stroke), ipsilateral strides unchanged, forward velocity unchanged (Fig. 4G-I); DNa02 shortens ipsilateral
  strides, mainly the return stroke (Fig. 4A-C); DNg13 activity changes precede rotation by about 150 ms
  (Fig. 6A). No DNg13 gain was found, so `dng13_gain` has no measured default.
- Bidaye et al. 2020 Neuron 108:469 (PMC9435592): full text through NCBI efetch (XML, 0.2 MB): BPN
  anatomy, activation 10-150 Hz raising speed but not angular velocity, silencing removes fast straight
  bouts, P9 = descending neuron with ipsilateral turn. No numbers in mm/s were extracted (figures only).
- Dallmann et al. bioRxiv 2026.01.04.697356 ("A dedicated brain circuit controls forward walking in
  Drosophila"): through the web tool only (summaries), so wording UNVERIFIED: Roadrunner neurons (RRN) are
  one pair, FlyWire type CB0257 (hemibrain CL249), cholinergic, graded speed control, straight walking;
  "BPNs form a large cluster of >30 neurons" and are a different population.
- Geurten et al. 2014 (saccade numbers in the task text) was not fetched here.

## Steering: what was built
`motor.MeasuredSteeringReadout` (provenance "measured"): yaw rate (left turn +) =
4 x K02 * (DNa02 left - right) + 1 x K01 * (DNa01 left - right) (+ optional DNg13, P9), K = gamma kernels,
unit area, peaking about 130 ms after the spikes (DNa02 narrower). DNa01 and DNa02 slow the drive of their own
side by yaw/199; DNg13 speeds the opposite side. The body's turn per drive difference is fitted to the five
calibration points (residual at most 17 deg/s). Inner drive limited to -max_reverse (0.4), so at most
199 x 1.4 = 279 deg/s is requested. Not measured: kernel shapes (matched by eye), the negative lobe of the
DNa02 filter (omitted), DNg13's gain, P9's turn gain (`p9_turn_gain`, default 0).
Config keys: `motor_mapping` ("hand-made" default | "measured"), `dna02_gain`, `dna01_gain`, `dng13_gain`,
`p9_turn_gain`, `steer_lean` (as before), `shuffled_seed` (control: scrambled connectome, fast engine),
`direct_stim` (experiment control: forced spikes on named neurons, a `DirectStimulus` sense).

## Steering: pre-registered tests
Direct stimulation of the left DNa02 in the closed-loop body (whole brain, walking-run edits, no odor;
DNa01/DNa02 held at a hand-set 40 Hz resting rate by forced spikes; the stimulus adds spikes from 1.2 to
2.6 s). Steady yaw = stimulus window minus the window before.
- **v1** (`runs/motor-steer/PLAN.md`, 3 seeds, 7 arms): means none 10, +25 Hz 103 (predicted 100),
  +50 Hz 163 (199), +100 Hz 226 (279), see-saw (left 90, right 0 Hz) 183 (279), oDN1 control -1, scrambled
  connectome 163 (identical to +50 by construction: the DNs are forced). Dose, monotone, controls and 15 deg
  within 0.4 s passed; see-saw missed the dose band and the over-200 deg/s rule. **NOT MET.** The request out
  of the measured mapping was as predicted (195-271 at +50, 398-489 at +100, 279-392 for see-saw); the body
  gave about 80 % of the calibrated yaw, and my 279 cap was too high (the body's turn saturates near 240).
- **v2** (`runs/motor-steer/PLAN2.md`, new seeds 930-935, none / +100 / see-saw, rules set after v1,
  mapping unchanged): +100 Hz 225 deg/s (281, 229, 262, 239, 188, 149), see-saw 234 (233, 296, 254, 230, 190,
  201), none 3.9. 15 deg of heading after onset in 0.10-0.28 s (including the 150 ms neural lag); over
  200 deg/s in 5 of 6 and 6 of 6. **MET.** So a big DNa02 asymmetry reaches saccade speeds through the
  measured mapping and the body's drive range, with no separate turning rule.
Not shown: that the brain itself makes DNa02 fire asymmetrically at these sizes (the other helpers' and the
earlier steering runs say the model's own left-minus-right is a few Hz with 71 Hz of per-step noise), so a
brain-driven fly still turns weakly; the mapping only no longer hides it. The turn is also not yet compared
with measured free-walking saccade durations (about 40-120 ms for 15 deg, Geurten et al. 2014, from the task
text, not read).


## Speed: what was built and the test
`motor.WalkingCommandReadout` (provenance "brain"): forward drive = 1.0 x clip(1 + (mean rate of the
command neurons - rest) / span, 0.3, 1.5); optional `WalkingCommandDrive` (stand-in background, off by
default). Config keys: `speed_mapping` ("fixed" default | "measured"), `speed_cell_types` (annotation
types; default is the literature set RRN + P9 + oDN1), `command_rest_hz`, `speed_span_hz`, `speed_floor`,
`speed_ceiling`, `speed_tau_s`, `command_drive_hz`, `command_drive_mv`.
Identification: BPN not in the annotation (see "Sources not found"); Roadrunner neurons RRN = CB0257
(`720575940633362145` left, `720575940639781027` right) are the named speed neurons that exist. P9 = DNp09
(2 types per side: DNp09 and DNp71), oDN1 = DNg97. In the screen (one seed, scratch) RRN at 50/100/150 Hz did
not raise P9 or oDN1 (P9 58-62 vs 61 Hz, oDN1 71-78 vs 80), and raised DNg100 (+30 Hz at 150), DNge050 (+23),
DNge018 (+20), DNge035, DNg13 (+20), DNa06, DNg75. So the speed readout in the test reads DNg100 + DNge018 +
DNge050, selected from that screen (not literature neurons; label hand-found).
**Test** (`runs/motor-speed/PLAN.md`, seeds 920-922, RRN forced from 1.2 to 2.8 s): mean speed ratio
(window over own pre-window) none 0.98, 50 Hz 0.96, 100 Hz 1.26, 150 Hz 1.38, scrambled connectome 0.96. Speed
13 -> 18-20 mm/s at 150 Hz (forward drive 1.5 = the body's maximum); command neurons 0, 1.7, 10.4, 20.0, 0 Hz.
Rules: S1 (150 Hz at least 1.2) yes, S3 controls yes, S4 (10 Hz rise) yes, S2 (strict order none < 50 < 100
< 150) NO, because 50 Hz barely moves the command neurons (1.7 Hz). **NOT MET (S2).** It is a threshold,
not a ramp. The size of the rise is set by the hand-set span (25 Hz) and the body's drive ceiling 1.5, so it
shows direction and control, not the real fly's gain (no published number was found).
Not done: stimulating P9 or oDN1 directly, because they were not the neurons RRN drove; BPN itself; the
foraging loop with `speed_mapping = "measured"` and smell (the smell suppression above would slow the fly,
opposite to the real fly).


## Why smell lowers oDN1 and P9 (exploratory, runs/motor-screen/s1.json, s2-dose.json)
Whole brain with the loop's edits and the walking-state background on DNa01/DNa02/P9/oDN1 (400 Hz x 2 mV),
vinegar receptors of six glomeruli forced on both sides, rates averaged over two sides, 1 s after 0.5 s warm-up,
one seed each (seed 1: 100 Hz; seed 2: 20, 50, 100 Hz):

| receptor rate | DNa02 | P9 | oDN1 | DNa01 | DNg13 |
|---|---|---|---|---|---|
| none | 82-85 | 61 | 80 | 59-60 | 23-24 |
| 20 Hz | 53 | 47 | 72 | 63 | 33 |
| 50 Hz | 57 | 41 | 70 | 73 | 34 |
| 100 Hz | 41-49 | 44 | 68-71 | 69-72 | 37-39 |

Presynaptic accounting (change in input rate x synapse count x sign, for oDN1 and P9): net GABAergic input
-28,000 against +15,000 cholinergic and -4,000 to -5,000 glutamatergic. The largest items: CB0580 (GABA,
the "walk-OFF candidate" of the feed track, +12-15 Hz, 900 synapses), CB0009 (GABA), AOTU019 (GABA, the
neuron of the side-signal crossing), DNge054 (GABA), DNg111 (glutamate), against VES005 and LAL081 (ACh).
Reading: the path is real wiring in the connectome (receptor input -> antennal lobe -> CB0580/CB0009/AOTU019,
then onto the walking descending neurons), sign taken from FlyWire's predicted neurotransmitter. It is already
at 20 Hz and then flat, a switch, like the all-or-nothing relay found before (docs/tracks/nav.md). Whether the
real fly has this inhibition is not decided by this; the real fly speeds up in odor (Alvarez-Salvado et al.
2018, direction only). Possible artifacts, not tested: our hand-made constant receptor input, the model's
neurotransmitter signs, the missing neuromodulation. Not fixed, since smell input belongs to another helper.

## Sources not found / not done
- BPN neurons: no FlyWire v783 annotation (searched `cell_type`, `hemibrain_type`, `synonyms` for "bolt"
  and "BPN": 0 hits). The only literature anatomy is "about 8 (Bidaye) or more than 30 (Dallmann) cells,
  soma at the posterior superior margin, dendrites in the lateral protocerebrum, axons along the contralateral
  midline to the SEZ", which is not enough to pick FlyWire cells. Confidence that a FlyWire type equals BPN:
  none; confidence that RRN (CB0257) is a speed neuron in the real fly: moderate (one preprint, read through a
  summarising tool).
- Speed-per-spike gain: no published number found; hand-set.
- DNg13 gain: no number found.

## Loop parity and tests
`scripts/loop_parity.py` with default settings (runs/loop-parity/before from the code before this work, after
from the code with it): brain_full, brain_wind and handmade SAME; brain_sight differs in one value, one
`eye_light` entry of row 16 (0.59453880 vs 0.59453893, 1e-7, every other field identical): rendering noise,
not the loop. The main checkout's older after6 run equals my "before" in all four scenes, so the 1e-7 is run-to-run.
`FLY_BRAIN_SLOTS=0 uv run --frozen pytest -q`: 183 passed (17 new in tests/test_motor.py). The pre-registered
runs and summaries are copied into `docs/tracks/motor-runs/` (runs/ is not committed).

## Downloads
- The Rayshubskiy et al. preprint PDF (4.2 MB, https://cdn.elifesciences.org/preprints/102230/elife-preprint-102230-v1.pdf), saved by the fetch tool into the session's tool-results folder (not the project); text and the first
  three figure images extracted with pdftotext and a small script.
- Bidaye et al. 2020 full text XML from NCBI efetch (0.2 MB), scratch folder only.
Nothing else, nothing installed.
