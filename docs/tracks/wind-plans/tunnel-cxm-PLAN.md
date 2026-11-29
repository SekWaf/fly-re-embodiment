# Wind tunnel: brain fly with the measured smell input (written before running, 2026-11-29 04:55)

Why: runs/fictive-odor showed that with the loop's 6-glomerulus smell input, odor on one antenna
mostly inhibits the far-side DNa02 and barely raises the near side, while the measured input of
step 4 (every receptor type's measured response to apple cider vinegar, adaptation, measured
antennal lobe, gap junctions; scripts/odor_dn_trace.py MEASURED) gives the real see-saw
(PLAN-measured.md, MET 4/4). Real flies get the measured-like input, so the brain fly should use it.

Walker braincxm (scripts/tunnel_test.py --study cxmeasured): exactly braincxa (compass model,
measured steering mapping, search stand-in with accumulating turns, wind sense) plus the measured
smell input. Scene, odor pulse and measures as runs/tunnel-cx. New seeds 1020-1027.
This plan is written before runs/tunnel-cxa (the accumulating search alone) is judged.

Judged once: MET if the brain fly passes the whole real-fly yardstick, pooled over 8 trials:
upwind velocity during > before and rising in >= 6 of 8 trials; ground speed during > before
(faster in odor); turn probability after > during; ground speed after < during.
Reported: the size of the upwind rise against runs/tunnel-cx braincx and runs/tunnel-cxa braincxa.

## Result (judged once, 2026-11-29 08:10, tunnel_test.py --study cxmeasured summary): NOT MET

Pooled before / during / after (8 trials): upwind 0.03 / 0.65 / 1.28 mm/s, up in 7 of 8 (met);
ground speed 4.63 / 4.60 / 3.18 (faster in odor: NOT met; slower after: met); turn probability
0.342 / 0.399 / 0.315 (more turns after: NOT met).
Size of the upwind rise: +0.63 mm/s, against +0.57 for the compass model with the 6-glomerulus
input (runs/tunnel-cx braincx) and +0.98 for the accumulate search with that input
(runs/tunnel-cxa). The measured smell input, which gives the real one-antenna see-saw
(runs/fictive-odor PLAN-measured MET), did not make upwind walking in the tunnel stronger, and
with it the fly turned more in odor (0.40), where the real fly turns less.
