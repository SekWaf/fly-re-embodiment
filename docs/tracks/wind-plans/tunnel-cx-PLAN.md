# Wind tunnel with the separate compass model (written before running, 2026-11-28 22:40)

Owner decision 2026-11-28: the compass and goal-steering run as a separate published model
(src/fly_reembodiment/cx_model.py). runs/cx-link (MET): its PFL3 output reaches the brain's
DNa02 with the right sign (turn-left pattern: DNa02 left-minus-right +57 to +106 Hz over the
turn-right pattern, odor off; +10 to +21 Hz with odor on).

Odor input to the model: the brain's vinegar projection neurons (DM1, VA2; circuit readouts),
because the connectome model does not drive FB5AB with measured smell input (step 4,
docs/tracks/smell.md). Gate = x/(x + 5 Hz), x = rate above 2 Hz (hand-set). Wind input: the
brain's Johnston's organ zone C/E neurons. Self-motion: the body's yaw rate.

Scene and measures exactly as runs/tunnel (Alvarez-Salvado wind tunnel, odor 10-20 s, 35 s).
Arms (scripts/tunnel_test.py --study cx), seeds 960-967 each, loop brain as runs/tunnel's
brain fly except the measured steering mapping (motor_mapping = measured):
- braincx: plus the compass model (extra_parts cx_model, defaults);
- brainmeas: without it (control).

Judged once (summary): compass model MET if, pooled over the 8 braincx trials, upwind velocity
during odor (2-3 s) > before, it rises in >= 6 of 8 trials, and braincx's pooled upwind
velocity during odor > brainmeas's.
Reported: the full brain yardstick for braincx (also faster in odor, more turns after, slower
after; scored against runs/tunnel-saccade's MET yardstick), the control's numbers, the
compass phase / goal / PFL3 traces, turning speed.
