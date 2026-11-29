# Compass model to brain link: does PFL3 output reach the steering neurons? (written before running, 2026-11-28 22:30)

Owner decision 2026-11-28: the compass and goal-steering run as a separate published model
(src/fly_reembodiment/cx_model.py; docs/tracks/cx-model-survey.md), writing into the brain's
real PFL3 neurons. FlyWire: left-soma PFL3 -> right DNa02 (258 synapses) and DNa03 (208);
right-soma PFL3 -> left DNa02 (238) and DNa03 (244). Real flies: DNa02 on one side higher ->
turn to that side (Rayshubskiy et al.); PFL3 -> DNa03 -> DNa02 (Westeinde et al. 2024).

Run (scripts/cx_link_test.py): open loop, PFL3 driven at the model's rates (symmetric
12.7/12.7 Hz; turn-left 16.0/9.3; turn-right 9.3/16.0; or none), odor off/on, 1 s each,
first 0.3 s left out. Loop brain (feed_closed_test config incl. walking stand-in), seeds
950-953; source brain, seeds 950-951 (reported only).

Judged once: MET if, in the loop brain with odor off, the DNa02 left-minus-right difference
under turn-left minus that under turn-right is >= 10 Hz in >= 3 of 4 seeds.
Reported: odor on; source brain; DNa03, DNa01; the symmetric pattern (the brain's own bias);
predicted yaw from the measured mapping (4 deg/s per Hz DNa02, 1 per Hz DNa01).

## Result (judged once, 2026-11-28 22:20)

**MET.** Loop brain, odor off: DNa02 left-minus-right under the turn-left PFL3 pattern minus
under turn-right = +106, +80, +57, +87 Hz (4 of 4 seeds). Example seed 950: turn-left pattern
DNa02 left 71 / right 14 Hz; turn-right 17 / 66 Hz. With odor on the effect shrinks to +10 to
+21 Hz. Source brain (reported): +23, +31 Hz odor off; +11, +4 odor on (its odor drive makes
DNa02 left 55 Hz higher than right regardless). DNa03 stays silent: the effect goes through the
direct PFL3 -> DNa02 synapses. Predicted yaw from the measured mapping: 260-430 deg/s odor off
(above the body's ~240 deg/s limit), 50-105 deg/s odor on.
