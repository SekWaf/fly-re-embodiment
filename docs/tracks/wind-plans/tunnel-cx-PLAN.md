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

## Result (judged once, 2026-11-28 23:45)

**MET by the rule, but the effect is small.**

| pooled, 8 trials each | before | during odor | after |
|---|---|---|---|
| with compass model: upwind velocity, mm/s | 0.58 | 1.15 | 2.60 |
| without (control): upwind velocity, mm/s | 1.08 | 0.94 | 0.51 |
| with compass model: ground speed, mm/s | 4.65 | 4.92 | 4.75 |
| with compass model: turn probability | 0.35 | 0.36 | 0.33 |

Upwind velocity rose in 6 of 8 trials with the compass model (5 of 8 without). The rise
(+0.6 mm/s) is about a twelfth of the published model's (+7.5 mm/s, runs/tunnel-saccade).
Full brain yardstick with the compass model: upwind up yes, faster in odor yes (4.65 -> 4.92),
slower after yes, more turns after NO; not brain-like overall.

Diagnosis (exploratory, traces): the model's wind estimate is right (3 deg mean error), the
odor gate opens (vinegar relay neurons 61 Hz, gate 0.92), but the PFL3 left-right difference
it sends is only 3-6.5 Hz, and with odor on the brain's own odor drive onto DNa02 shrinks
the PFL3 effect (runs/cx-link: +10-21 Hz with odor vs +57-106 without). Heading error to
upwind fell in some trials (e.g. 169 -> 16 deg) but not steadily.
