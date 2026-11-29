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
