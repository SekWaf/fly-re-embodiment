# Step 2c: resting firing along the whole wind path into the compass (written before running, 2026-11-28 20:50)

Why: runs/wind-baseline (Result, NOT MET): with measured resting firing on WL-L (LAL138), R1 and
R3a, wind still did not reach them, because WL-L's own wind inputs in the wedge are silent in the
model. Real central neurons on this path fire at rest and wind pushes them up or down (APN3
28.6 Hz, WPN 8.4 Hz, Suver et al. 2019; WL-L 31 Hz, R1 4.5 Hz, R3a 5.2 Hz, Okubo et al. 2020).
Owner, 2026-11-28, asked whether to extend resting firing to the unmeasured relays: "do what
reality does".

Change (opt-in; default fly unchanged; labelled stand-in): as runs/wind-baseline, plus resting
firing on the wind relays before WL-L, chosen from the wiring alone (scripts/wind_baseline_test.py
chain_members, saved to members.json):
- A (23 neurons): give >= 1% of a WL-L neuron's input and lie within 2 connections of the
  antenna's wind neurons (PLP039 x7, WED034/035 x4, WED018, CB2523, CB3648, CB2865 x2, WED007,
  PLP170, CB2565, CB2081). Rate borrowed from the measured wedge projection neurons: 8.4 Hz.
- B (21 neurons): give >= 1% of an A neuron's input and lie 1 connection from the antenna's wind
  neurons. Rate borrowed from the measured second-order relay APN3: 28.6 Hz.
The rates for A and B are BORROWED (not measured for these cells). Same 2 mV events; each
group's input rate calibrated once (seed 419, no wind, no odor) to match its rest rate within 15%.

Run: seeds 420-423; odor off and on; wind none or from 8 directions; as runs/wind-baseline.
Judged once, same rules as runs/wind-baseline: MET if in >= 3 of 4 seeds, both sides, ER1 rate
tuning >= 1.0 Hz and LAL138 >= 3 Hz, each preferring wind from the opposite side (within 90 deg).
Precondition: no-wind rates within 25% of targets. If MET: pre-register the closed-loop compass
and upwind test (option C). If NOT MET: report the stage where tuning stops, then stop extending
(the next step would be a separate navigation-centre model, which is the owner's call).
Reported, not judged: A and B tuning, ER3a, EPG, PFL3, DNa02, LNO, PFNa.

## Result (judged once, 2026-11-28 21:05, seeds 420-423)

**NOT MET.** Resting rates were right (no wind: WL-L 36.9, ER1 4.6, ER3a 4.5, relays A 8.4,
relays B 29.0 spikes/s), but wind direction still did not reach WL-L or R1:

| odor off, mean of 4 seeds | rate change over 8 winds | preferred direction by seed |
|---|---|---|
| relays B (2nd order) left / right | 6.3 / 4.6 Hz | 313, 307, 310, 314 / 39, 32, 43, 36 (consistent) |
| relays A (wedge) left / right | 0.5 / 0.6 Hz | scattered |
| WL-L (LAL138) left / right | 2.9 / 1.7 Hz | 125, 219, 40, 251 / 144, 302, 173, 61 (scattered) |
| ER1 left / right | 0.45 / 0.65 Hz | scattered |
| EPG, PFNa, PFL3, DNa02 | 0 | silent |

Where it stops: the second-order relays carry wind direction clearly once they fire at rest;
the wedge relays (A) and WL-L do not (group means; opposite preferences inside group A could
cancel, but the single WL-L cells are the judged measure). WL-L's largest inputs (LAL047 11-13%,
WED181 6-7%) lie 3 connections from the antenna and were outside the pre-registered set.
Per the plan, the extension stops here; the next step (a separate navigation-centre model, or
whole-brain resting activity) is the owner's call.
