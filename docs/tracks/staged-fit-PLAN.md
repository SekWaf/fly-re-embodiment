# Repaired brain: fit each stage to its recordings before the next (2026-12-14, written before any fit5 run)

Why: signal-audit part C. The all-at-once fit (v4) left the first smell relay 3-15x below the recordings it was fitted to, and no wind
recording was in the fit, so wind died after one synapse. Question: **when the cells along the way fire as recorded, does the brain turn into
the wind when it smells food, without being taught to turn?** This tests the owner's possibility 1 (something inside fires wrongly) against
"the wiring does not do it".

Stages: (1) antennal lobe alone (relay_fit.py: 13 Olsen points, Gaudry ratios, resting ranges), then frozen. (2) Whole map: lateral horn,
mushroom body, resting rates, DNa02/DNa01 one-sided smell as in v4, plus wind: LAL138 rest 31, at 60 deg far side +20 / near side -12 (middle
of the ranges read in Okubo 2020 Fig. 8D), PFNa +17 toward its side (Currier 2020 Fig. 1E, by eye), ER1 4.5 and ER3a 5.2 rest and tuning order,
CL249 rest 6. Seeds 31-34, 600 steps, script fit5.py (built by make_fit5.py).

Calibration gate per brain (else "not repaired": reported, still counted): relay median error <= 30% inside the whole map; LH loss <= 0.85;
MBON loss <= 0.6; LAL138 rest 18-44, far side up and near side down by >= 4; PFNa 8-34; DNa02 rest 9-29, one-sided smell +9 to +19 same side.

Held-out test (never shown to the fit): vinegar 0.135 on both antennae + wind from 45/90 deg, legs replayed, exactly as signal-audit part C.
Turn order toward the wind >= 12 deg/s and >= 8 more than wind without smell. Pass: >= 3 of 4 brains and mean > SD.
Against: no change with smell, or turning away. 135/166 deg also reported, not scored.
Pass -> front/behind walking, untaught. Fail -> these recordings do not determine where smell and wind join; it must be measured or taught. Say so.

Cannot show: that the recorded cells are the real route; four fits of one map are not four flies; the wind cells' 15 Hz is assumed.

## Results (2026-12-14, brains 31, 33, 34 done; 32 training)
All three pass every calibration gate. Held-out turn toward the wind, deg/s, smell + wind (wind alone):
| Brain | 45 deg | 90 deg | Verdict (needs >= 12 and >= 8 more than wind alone) |
|---|---|---|---|
| 31 | 0.9 (0.3) | 0.7 (0.3) | fail |
| 33 | 7.8 (6.3) | 7.2 (6.0) | fail |
| 34 | 7.6 (6.4) | 6.6 (6.5) | fail |
Three of four fail, so the rule cannot be met whatever 32 does: **NO**. Wind alone now turns 33 and 34 about 6 deg/s; smell adds 0.1 to 1.5.
Memory cells (Kenyon) average 21 Hz at vinegar 0.135 in 34 (15-17 in 31, 33): still far too strong, no target for it in this fit.
34 has 241-243 cells still changing by > 5 Hz between 2 and 3 s, also at rest; the averages of the relay, horn, wind and turn cells are flat from 0.4 s on.
