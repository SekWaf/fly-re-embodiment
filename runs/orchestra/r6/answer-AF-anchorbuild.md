# AF speed anchor and walking food test

The build is ready for the orchestrator in `runs/speed-anchor/`. Run `bash runs/speed-anchor/queue.sh` to launch or add `--resume` to continue the same pinned run. The queue enforces a clean first launch, at most three brain workers, 120 seconds between brain starts and at least 18 GiB available at admission. It stops before Stage C if either anchor gate fails.

**Original body curve.** `calibrate_small_gait_commands.py` used the food-free native body with reflected strides, seed 0, 20 ms coupling and 1.2 s trials. Its fit used signed forward displacement over the final 0.6 s, subtracted the zero-drive rate, and interpolated the endpoint to 2.616779534 mm/s at drive 0.212769406. Independent review reproduced the manifest arrays. Stage A retains those points and uses the registered 1 to 4 s thorax path metric with fallback seeds 1, 2, and 3. The 0.2 s body smoke recorded bilateral drive 0.43 at the controller and 0.43 at all six CPG target amplitudes throughout.

**Anchor and scorer.** Stage B imports the existing restored-state assay at 11.8 Hz Roadrunner input, clean air, 2 s and the eight registered seeds. The anchor calculator checks body speed and bilateral Roadrunner rates, then saves and pins the mapping. Unit checks exercised the real native decoder at the 7 mm/s anchor and the measured ceiling. Stage C has 48 configurations. Repository searches found no prior trial use of seeds 24208–24211. The synthetic scorer fixtures covered PASS, same-sign yaw, increased travel without radial progress, all three failed input gates, and INVALID for a missing trial. The no-brain checks also covered plume reflection, settings, clean launch, resume, and queue stops on anchor refusal.

**Pre-run deviation.** All three Stage C arms have leg sensing enabled. The scorer audits delivered encoder drive against replay and requires positive hook, club, and touch activity in at least three of four seeds per arm, bearing, class, and side. The inherited matched legs-off recruitment comparison is unavailable. Independent review accepted the weaker delivery check with this limitation recorded in the plan. Coincident afferent activity can include spontaneous spikes.

| 0.2 s walking smoke | Rows | Wall seconds per simulated second |
|---|---:|---:|
| Active | 10 | 433.17 |
| Blind | 10 | 272.44 |
| No yaw | 10 | 248.11 |

The smokes ran sequentially with a separate `SMOKE` anchor. All exposed the requested command, forward request, bilateral Roadrunner, and labellum fields. Blind exposure was zero and the applied and decided no-yaw drives were exactly bilateral. The no-yaw pose replay decoded as 11 frames with 10 image changes. The smokes establish telemetry and configuration only.

All six no-brain tests passed. Independent prelaunch review checked the plan and ten script pins, calibration provenance, and labellum frame alignment. Registered Stage A/B/C results, the frozen anchor, the walking score and visual review remain for the orchestrator. No `src/` edits or commits were made.
