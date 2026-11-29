# Search turns as real pivots (written before running, 2026-11-29 08:40)

Why: runs/tunnel-cxsac (NOT MET, only "slower after odor loss" failed). The published walker's
saccade rule (outer legs 1.0, inner 0) made the body turn after odor loss (88-158 deg/s) but
raised the mean leg drive above the in-odor level, so the fly walked faster (5.0 -> 6.9 mm/s).
In the published-model walker (runs/tunnel-saccade, MET) 1.0 is that walker's own normal drive
(base_drive 1.0); the brain fly's normal walking drive is 0.43 (cx_model base_drive). Real flies
turn mostly by pivots, in which forward speed falls: the outer stride is kept and the inner
stride shortens (Yang et al. 2024 Fig 1D-E and Fig 4; docs/tracks/slow-turn-lit.md). Body check
without brain (runs/tunnel/turn_sweep_pivot.json): outer 0.43 / inner 0 turns at 69 deg/s with
ground speed 3.7 mm/s, against 7.1 mm/s walking straight at 0.43; at outer drive 0.13 (the
slowed search drive) the body barely turns (2-4 deg/s) even with the inner side reversed.

Change (cx_model search_mode "pivot", opt-in): as "saccade", but the rule's drive pair is taken
relative to the fly's normal walking drive: outer 0.43 x 1.0, inner 0.43 x 0. Nothing else
changed (accumulating target, measured steering mapping, compass model, 6-glomerulus smell input
as in runs/tunnel-cxa / -cxsac). New seeds 1050-1057.

Judged once, same rule as runs/tunnel-cxs / -cxa / -cxsac (tunnel_test.py --study cxpivot
summary, field search_met): MET if, pooled over 8 trials, turn probability after > during,
ground speed after < during, upwind velocity during > before, and upwind velocity rises in >= 6
of 8 trials. Reported: faster in odor; body turning speed and mean leg drive after odor loss.

## Result (judged once, 2026-11-29 09:30, tunnel_test.py --study cxpivot summary): MET

Pooled before / during / after (8 trials): upwind -0.19 / 2.96 / 1.76 mm/s, up in 7 of 8 (met);
ground speed 4.72 / 4.79 / 3.70 mm/s (slower after: met; faster in odor: yes); turn probability
0.341 / 0.374 / 0.385 (more turns after: met, by a small margin). search_met and
search_brain_like_model both true: the brain fly with this stand-in now shows all four parts of
the real-fly pattern (Alvarez-Salvado et al. 2018) in the wind tunnel.
Reported: body turning speed after odor loss 58-66 deg/s per trial (in odor 51-64; accumulate
version 32-40; saccade version 88-158); mean leg drive after 0.21-0.22 (in odor 0.23-0.29).
Per-trial upwind rise (mm/s): 0.28, 2.99, -0.12, 6.35, 5.87, 3.65, 5.12, 1.10.
Limits: the turning probability rise is small (0.374 -> 0.385); 8 trials; the 6-glomerulus smell
input (measured input not tested with this rule).
