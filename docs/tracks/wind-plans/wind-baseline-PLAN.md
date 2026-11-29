# Step 2b: measured resting firing on the wind path into the compass (written before running, 2026-11-28 19:05)

Why: runs/wind-sub (Result) found that wind direction never reaches the ring neurons, not even
below threshold. The whole-brain trace (runs/wind-sub/trace_report.json, exploratory) shows the
signal passing the first relays from the antenna (209 neurons tuned at step 1, 65 at step 2) and
stopping before the ring neurons. In real flies the path into the compass is (Okubo et al. 2020,
Neuron 107:924, PMC7507644, read this session): antenna -> AMMC -> wedge -> WL-L -> contralateral
LAL -> R1 (and R3a) -> E-PG. Every cell on the last part fires at rest and is pushed up or down
by wind: WL-L 31 +- 12.6 spikes/s (excited by contralateral wind, inhibited by ipsilateral and
head wind), R1 4.5 +- 1.7, R3a 5.2 +- 2.7 (excited by contralateral wind, suppressed by
ipsilateral). In the model all of them are silent at rest, and their wind input is mostly
inhibitory, which cannot act on a silent cell. Wedge projection neurons also fire at rest
(8.4 Hz, Suver et al. 2019) but do not project to the central complex (both papers), so they are
not used here.

FlyWire match for WL-L: LAL138 (one per side, GABA; FlyWire's transmitter note cites Okubo 2020;
its axon goes only to the opposite side's ER1: left->right 142 synapses, right->left 85).

Owner decision 2026-11-28: background firing only where needed, with measured rates, labelled.
Change (opt-in; default fly unchanged): background drive on LAL138, ER1, ER3a (all subtypes),
2 mV per input event (hand-set, as the existing walking stand-in), with each type's event rate
calibrated once (scripts/wind_baseline_test.py calibrate, seed 409, no wind, no odor) so the
type's mean firing in the whole brain matches the measured rest rate (31, 4.5, 5.2 Hz; accept
within 15%). The calibration looks only at resting rates, never at wind responses.

Run: source brain, open loop, seeds 410-413; odor off; wind none or from 8 directions (as
runs/wind-sub: Johnston's organ zone C/E at 80 Hz); 1 s per trial, first 0.2 s left out.
Reported variants: odor on (vinegar, as runs/wind-sub); background on ER1/ER3a only (no LAL138).

Judged once (judge), MET if in >= 3 of 4 seeds, for both sides:
- ER1: first-harmonic rate tuning over the 8 winds >= 1.0 Hz, preferred direction within 90 deg
  of contralateral (left 270, right 90; + = wind from the left);
- LAL138: rate tuning >= 3 Hz, preferred direction within 90 deg of contralateral (left 270,
  right 90).
Precondition (checked, not an outcome): no-wind rates within 25% of the measured rest rates.
If MET: next is a pre-registered closed-loop test of whether the compass and then the fly's
heading respond to wind (option C), and the owner decides whether this background joins the
default fly. If NOT MET: report the stage where tuning stops; no tuning of the background.
Reported, not judged: ER3a, EPG, PFL3, DNa02, LNO, PFNa tuning; both variants.

## Notes before judging (2026-11-28 19:30)

Calibration (seed 409) reached LAL138 31.2, ER1 4.8, ER3a 5.5 spikes/s at input rates 192, 97
and 107 events/s (calibration.json). Seeds 410 and 411 stopped with a MemoryError at 19:07 (both
at the same moment, while helper runs were using the other brain slots); they are re-run with the
same seeds, one at a time, nothing else changed.

## Result (judged once, 2026-11-28 20:30, seeds 410-413)

**NOT MET.** Resting rates were right (no wind: WL-L/LAL138 26.6, ER1 5.0, ER3a 5.7 spikes/s;
precondition met), but wind did not move them in a consistent direction:

| odor off, mean of 4 seeds | rate change over the 8 winds (first harmonic) | preferred direction by seed |
|---|---|---|
| LAL138 left / right | 3.7 / 2.7 Hz | 56, 4, 346, 121 / 213, 131, 196, 307 (expected 270 / 90) |
| ER1 left / right | 0.40 / 0.37 Hz | scattered |
| ER3a left / right | 0.42 / 0.16 Hz | scattered |
| EPG, PFNa, PFL3, DNa02 | 0 | silent |

The changes are the size of chance variation and point in random directions, so they are noise.
Without the LAL138 background, ER1/ER3a look the same. Only LNO keeps a consistent preference
(left 270-292, right 52-75 deg) but stays below 1 spike/s.

Where tuning stops (exploratory, runs/wind-sub/trace404): WL-L's own inputs (LAL047 11-13%,
WED181 6-7%, CB3648, PLP039, WED034/035, WED018) are silent in the model and carry at most
0.1-1 mV of wind tuning below threshold; about 11-13% of WL-L's input comes from neurons with
any wind tuning. So the silent stretch begins in the wedge, one to two stations before WL-L.
No measured resting rates are known (to us) for those wedge cells; the measured wedge-area cells
(APN3 28.6 Hz, WPN 8.4 Hz; Suver et al. 2019) are different cells. Extending the background
further would need the owner's decision. The calibrated background is not tuned further.
