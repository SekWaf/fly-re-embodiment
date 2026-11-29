# Wind tunnel: search stand-in with turns adding up to one target (written before running, 2026-11-29 03:55)

Why: runs/tunnel-cxs (NOT MET) showed the stand-in's search turns never reached the body: each
turn was a separate 0.3 s goal, about ten a second alternating left and right, so they cancelled
(PFL3 left-right difference 0.7-2.6 Hz after odor loss). The published model itself does not
work that way: its turns add up to one target heading the fly keeps steering to
(plume.WindNavigator.drive). Change (cx_model search_mode = "accumulate"): the same OFF pathway
and turns, now added to one target heading, carried through PFL3 to the brain's DNa02 while the
OFF response is at least 0.01 (hand-set); below that the target rests on the current heading.
No other change; the 0.3 s hold is no longer used. Open-loop check (tests/test_cx_model.py): the
PFL3 left-right difference after odor loss is about 1.9 times the first version's.

Scene and measures as runs/tunnel-cxs; brain fly with the compass model, the measured steering
mapping and this stand-in (walker braincxa, scripts/tunnel_test.py --study cxacc); NEW seeds
1010-1017 (not the seeds the first version failed on).

Judged once, same rule as runs/tunnel-cxs: MET if, pooled over 8 trials, turn probability after >
during, ground speed after < during, upwind velocity during > before, and upwind velocity rises
in >= 6 of 8 trials. Reported: faster in odor, body turning speed after odor loss.
