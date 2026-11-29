# Wind tunnel: search stand-in turning the body with the published model's own rule (written before running, 2026-11-29 06:25)

Why: runs/tunnel-cxa (NOT MET) showed the brain asks for more turning after odor loss (87-198
deg/s vs 49-92 in odor) but the body turns less (32-39 vs 45-60 deg/s): the stand-in's slowing
halves the leg drive, and in the measured steering rule a turn only slows the inner legs, by at
most 1.4 x the forward drive (motor.apply_turn_delta), so a slow fly can barely turn. Real flies
also lengthen the outer legs' strides when they turn (DNg13, Yang et al. 2024), but DNg13 has no
rate-based gain (docs/tracks/dng13-lit.md) and in our brain fires only with odor (13-23 Hz on,
0-5 Hz off), so it cannot help after odor loss. The published model's walker on our body turns
with the saccade rule (runs/tunnel-saccade, yardstick 7/7): outer legs toward drive 1.0, inner
toward 0, by the heading error / 15 deg.

Change (cx_model search_mode "saccade", opt-in): the search stand-in's adding-up target as in
runs/tunnel-cxa, but the turn toward it is made by that saccade rule, blended with the brain's own
leg drive by m = min(1, |error| / 15 deg) (hand-made blend; foraging.blend_search_saccade). The
stand-in no longer goes through PFL3. Everything else as braincxa (legacy smell input).
Walker braincxsac, scripts/tunnel_test.py --study cxsaccade, NEW seeds 1040-1047.

Judged once, same rule as runs/tunnel-cxs / -cxa: MET if, pooled over 8 trials, turn probability
after > during, ground speed after < during, upwind velocity during > before, and upwind velocity
rises in >= 6 of 8 trials. Reported: faster in odor; body turning speed after odor loss.
