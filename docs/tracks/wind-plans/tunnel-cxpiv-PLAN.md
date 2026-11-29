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
