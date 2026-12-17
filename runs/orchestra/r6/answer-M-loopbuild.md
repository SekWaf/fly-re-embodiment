# Closed-loop leg sensing

`leg_mechanosensation` defaults to `False`. At 20 ms coupling, the enabled MaleCNS loop reads the six named geometric FeTi angles and signed rates at the window boundary. Front-tarsus contact is true if an active ground contact occurred during any completed substep in the preceding window. The first window has no contact history. The frozen encoder starts fresh per trial and its rates enter the existing max-Hz merge. The trace records actual spike counts by class and side.

## Files

- `src/fly_reembodiment/foraging.py:480,1435,1767,2041` validates and connects the option. `physics.py:458,501,534` samples the body. `leg_feedback.py:12,80,110` adapts those samples to the encoder and counts spikes. `src/fly_reembodiment/leg_senses.py` is unchanged.
- `tests/test_leg_feedback.py:12` compares live and serialized replay rates and history over four recorded body windows, checks when touch first arrives, and checks the geometric angle and rate against the body-only recorder. The focused suite passed all nine tests.
- `docs/tracks/leg-loop-PLAN.md:1` registers the design. `runs/leg-loop/run.py:22,34,54`, `queue.sh:35,52`, `check.py:10` and `score.py:7` prepare the arms, queue and checks. `scripts/steer_pilot_run.py:127`, `steer_pilot_score.py:38,157` and `steer_pilot_smoke.py:17,160` share the original runner, audits and verdict thresholds. The queue records leg spike columns even in the feedback-off control to capture endogenous firing.

## Regression and smoke

Seed 24204, food left at 12 mm, 0.2 s per case. Absent and explicit false produced identical 10-row `trace.jsonl` files, 35,576 bytes each. SHA-256 `209c92b9628703379291349bdab9f438ecc3c6a8b826c585034980de5479cc44`. Available headroom at each start was 35.11, 31.82 and 31.65 GiB. The independent reviewer confirmed the settings, byte equality and spike totals from the saved traces.

| Enabled-window sum | Left | Right |
| --- | ---: | ---: |
| Hook | 37 | 57 |
| Claw | 63 | 48 |
| Club | 83 | 81 |
| Touch | 932 | 699 |
| DNa02 | 3 | 3 |
| AN03A008 | 5 | 3 |
| AN04B003 | 0 | 0 |

Evidence is in `runs/leg-loop/smoke/`. PowerShell flagged a diagnostic plot layout warning. All three manifests are complete.

The queue passed Bash syntax and no-brain checks for 48 trials, the mirrored plume, and scorer fixtures. The seed audit found no earlier runs using 24204–24207. The queue allows three workers, a 120 s start interval and a 16 GiB memory floor. The 8 s queue remains unlaunched. The single-seed smoke measures plumbing and cannot establish a steering, feeding or pathway effect.
