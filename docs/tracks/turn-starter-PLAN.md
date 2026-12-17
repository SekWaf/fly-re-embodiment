# What starts the turn into the wind? (2026-12-16, written before any run)

Why: the goal circuit seems to KEEP a heading (left-out-connections-PLAN.md), and with hDeltaC/hDeltaK silenced real flies still turn upwind in the first 5 s of smell and only lose it later (Matheson 2022, Fig. 6H, via helper search, not yet re-read by me). Best-supported starters: UpWiNs (Aso 2023, read by me): switching them on in clean wind turned freely walking, starved flies toward upwind from both sides, about 30 deg in 333 ms against about 12 in controls (Fig. 6E); they get smell through memory-output cells MBON-alpha3 (+) and MBON-alpha1 (-) and from the lateral horn. Real vinegar: about 25-35 deg/s in the first 2 s at crosswind headings (Alvarez-Salvado 2018, Fig. 5D, helper's plot reading).

Question 1: if UpWiNs are switched on in our brains in clean wind, does the fly turn toward the wind?  Question 2: does vinegar switch them on in our brains?
- Brains: frozen Q31-34 (main), repaired lo_31-34 (second look). Held still, walking legs, heading peak in.
- 8 headings x wind 45, 90, 135 deg on both sides (mirrored), clean wind.
- Arms: nothing; UpWiN named in the paper's text (SMP353, SMP354; 4 per side) +40 Hz; UpWiN wide (SMP353-356, 7 per side; membership of 355/356 is my ASSUMPTION) +40 Hz; control: 7 other SMP cells per side, matched for output contacts, +40 Hz (3 random draws); vinegar; both cell groups +100 Hz as a range check.
- Measure: turn toward the wind = the frozen turn order, (wind left - wind right) / 2, minus the same in 'nothing'. Also which descending cells change their left-right difference most.
- Input check: UpWiN firing in the arms; PFNa / LAL138 wind side present.
- Pass (route works): n = 4 brains, mean >= 8 deg/s, 95% t interval above 0, and above all three control draws. Otherwise the route from UpWiNs to the turn cells is broken in the model.
- Vinegar recruits them if their rate rises >= 5 Hz in 4/4 (size ASSUMED).
- Cannot show: that UpWiNs are what real flies use for vinegar (never tested); the cell match of a fly line to our map is by name only; +40 Hz is an assumed size.

## Result (2026-12-16 07:40)
Question 1, FAIL. Turn toward the wind caused by switching the cells on, mean of 4 brains (95%), deg/s; pass needed >= 8:
| arm | frozen Q31-34 | repaired lo_31-34 |
|---|---|---|
| UpWiN named +40 | 0.07 (-0.23 to 0.36) | 0.05 (-0.06 to 0.15) |
| UpWiN wide +40 | 0.04 (-0.31 to 0.38) | 0.07 (-0.09 to 0.23) |
| UpWiN wide +100 | 0.07 (-0.60 to 0.74) | 0.30 (-0.46 to 1.07) |
| control draws 1 / 2 / 3 | 0.04 / -0.11 / 0.00 | 0.01 / -0.07 / 0.00 |
| vinegar | 0.02 (-3.04 to 3.09) | 1.02 (-0.21 to 2.25) |
The push arrived: UpWiN rate rose by the amount set (the 'named' arm moves 8 of the 14 cells, so the 14-cell average rises ~23). Nothing was distinguishable from the controls.
Question 2, NO. Vinegar changes UpWiN by +1.2, 0.0, +2.2, +1.3 Hz (frozen); needed >= 5 in 4/4.
Anatomy (tw_out.py): UpWiNs have no direct contact onto any turn cell checked; their largest outputs are SMP108, FB6D, LHPV5e1, LHPV10d1, FB6I. In absolute input share, 2-4 steps carry 1e-5 to 1e-4 into DNa02 (unsigned, path counting, not a causal measure).
Observation, not a test (tw_side.py, no pass rule set beforehand): the wind's SIDE spreads to hundreds of central cell types when wind comes from 45 or 90 deg, but to only 1-4 types (> 2 Hz) when it comes from 135 deg, in the brains read. At 45 deg the side is strong in LAL138 (26-33 Hz) and PFNa (16-30) but about 0-1 Hz in DNa02. The 135-deg input itself is one-sided (46 zone-C cells on one side, none on the other). Recorded PFNa is also weak at 120-150 deg, so part of this may be real. The antenna encoder's shape between the four measured directions is hand-set.
Not shown: that real flies use UpWiNs for vinegar; that the cell match is right (by name; 355/356 assumed); hunger, which the real effect needed, is not in the model; held still, so no slow build-up over seconds was tested beyond the run length.

## Correction and rerun, written before running it (2026-12-16 08:05)
The independent check found that this test was not a fair copy of the fly experiment: the cells were already on for 0.4 s before the wind came, and scoring began another 0.4 s later, while Aso 2023 switched them on in steady wind and scored the first 333 ms. The result above stays as measured but does not support a claim about the first moment. DEVIATION, tw_on.py:
- Walking legs, heading peak in, wind from +-45, +-90, +-120 deg or none, 8 headings. 2 s of clean wind first. Then, from the very same state, one of: nothing; UpWiN wide +40 Hz; control draws 1 and 2 (+40 Hz); vinegar 0.135. Follow 2 s.
- Scored: turn toward the wind minus 'nothing', in 0-333 ms (main), 333-1000 and 1000-2000 ms; also per heading, so that opposite responses cannot cancel unseen; sides mirrored by design.
- Input checks in the same run: wind cells by side, smell cells by side, UpWiN firing, and their targets SMP108 and FB6D.
- Pass: same size as before, >= 8 deg/s in the first 333 ms, 95% interval over the 4 frozen brains above 0, above both controls. A pass would count against "the route from UpWiNs is broken".
- Also answered: in steady clean wind, does a mirrored left-right difference reach PFL3 and the turn cells (else: wind not transmitted), and does vinegar change it (else: smell not gating)? Transmitted = turn order toward the wind >= 8 deg/s either way, 95% interval clear of 0.

## Result of the rerun (2026-12-16 13:05; supersedes the first-moment gap above)
FAIL. Turn toward the wind caused in the first 333 ms, deg/s, n = 4 brains (95% t interval); pass needed >= 8:
| arm | frozen Q31-34 | repaired lo_31-34 |
|---|---|---|
| UpWiN wide +40 | 0.09 (-0.18 to 0.35) | 0.04 (-0.04 to 0.11) |
| control 1 | 0.04 (-0.12 to 0.20) | 0.00 (-0.02 to 0.01) |
| control 2 | -0.11 (-0.79 to 0.57) | -0.11 (-0.35 to 0.14) |
| vinegar | 0.35 (-0.41 to 1.12) | 0.61 (-0.33 to 1.55) |
Later windows are no better (UpWiN at most 0.12 frozen, 0.03 repaired). Largest single-heading UpWiN effect 0.5 deg/s, so no hidden opposite responses.
Inputs arrived: wind cells mirrored by side, smell cells 7.7 -> 13.9 Hz on both sides, UpWiN +40 Hz.
First relay: SMP108, the UpWiNs' most prominent target, changes by only +1.8, 0.0, +0.9, 0.0 Hz (frozen) and is silent at rest in 3 of 4 brains. FB6D changes by +3.2, +2.4, +1.6, +3.5 Hz. Aso 2023 reports that activating SMP108 itself also promotes upwind walking. So the signal already shrinks at the first step. This locates a loss; it does not prove its cause.
Clean wind, total turn order: NOT transmitted by the rule set above. Frozen 45 / 90 / 120 deg: -0.55 (-9.00 to 7.90), -0.78 (-8.84 to 7.29), 0.10 (-2.90 to 3.10); Q34 alone turns away at about 8.5. Repaired: 4.15 (-1.98 to 10.28), 3.17 (-1.74 to 8.09), 0.93 (-0.38 to 2.23). The PFL3 side difference has no common sign across brains.
Vinegar gives no common change of turn (frozen 333-1000 ms: +1.67, +0.13, -4.36, +2.82).
Cannot show: hunger is absent; the cell match is by name, 355/356 assumed; +40 Hz is an assumed size; held still; n = 4 fits of one animal's map.
