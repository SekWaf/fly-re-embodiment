**Scores correct — the frozen verdict is FAIL.** Independent recomputation from all 48 traces matched [score.json](<C:/My Projects (AW)/fly-re-embodiment/runs/speed-anchor/results/walk/score.json>) for all 118 input checks, net yaw, both progress contrasts, absolute progress, walking speed and time, saturation, Roadrunner rates, and DNa02 firing while walking.

**Mismatches with the post-run observations.** Three blind ahead trials differed from their matched bearings. The odor difference was larger at release than the suggested 2%. Requested speed sometimes reached the ceiling. Pose replay confirmed all 709 logged sugar-contact frames and found one additional borderline frame in blind 24211 at 5.94 s. Its reconstructed tip was 1.499923 mm from the center of the 1.500 mm patch. The live contact flag was off and the feeding command was on. The scorer correctly used the registered live flag.

**Pin and timing check.** The frozen plan body, all ten script pins, anchor inputs, both anchor copies and sidecars, model-source fingerprints, and all 48 trace hashes matched disk. Both anchor copies had SHA-256 `798065c54d2b626ad22c8a2adddf88d9d914c6b90c46e5ac63334f72d20dfbf8`. The last sidecar was written at 13:32:26.174 PT, the first worker log was created at 13:32:26.200, and the first trial manifest began at 13:32:33.727. `queue.log` records all eight Stage B saves followed by `FAIL`. The subsecond ordering comes from file timestamps.

<details>
<summary>Recomputed walking and saturation values</summary>

Values are mean ± sample SD across four seeds per row. Saturation is the percentage of 20 ms windows at the ceiling. Individual percentages follow seed order 24208–24211.

| Arm and food bearing | Net yaw (°) | Mean speed (mm/s) | Time above 1 mm/s (%) | Walking DNa02, left / right (Hz) | Saturation (%) | Saturation by seed (%) |
|---|---:|---:|---:|---|---:|---|
| Active left | 19.47 ± 24.19 | 2.66 ± 1.25 | 75.6 ± 26.5 | 4.11 ± 0.94 / 2.96 ± 0.64 | 5.44 ± 6.27 | 1.50, 14.50, 1.00, 4.75 |
| Active right | 18.17 ± 14.51 | 3.84 ± 0.94 | 96.6 ± 1.9 | 5.34 ± 0.55 / 3.66 ± 0.52 | 14.25 ± 12.13 | 28.25, 20.50, 5.00, 3.25 |
| Active ahead | −0.08 ± 6.60 | 1.69 ± 0.73 | 53.8 ± 25.2 | 3.17 ± 1.40 / 3.00 ± 1.29 | 3.19 ± 2.41 | 0.75, 2.50, 3.00, 6.50 |
| Active behind | 5.04 ± 10.85 | 3.47 ± 1.72 | 80.2 ± 32.4 | 4.19 ± 0.48 / 2.83 ± 0.47 | 13.94 ± 10.26 | 20.00, 10.75, 24.00, 1.00 |
| Blind left, right, behind¹ | 41.53 ± 48.79 | 4.37 ± 0.23 | 97.0 ± 2.3 | 5.13 ± 0.71 / 2.77 ± 0.26 | 20.31 ± 4.80 | 23.50, 24.75, 18.75, 14.25 |
| Blind ahead | 6.19 ± 5.83 | 2.68 ± 1.32 | 66.6 ± 22.2 | 3.53 ± 0.90 / 3.02 ± 1.53 | 10.19 ± 9.80 | 7.00, 24.75, 3.75, 5.25 |
| No-yaw left | 0.47 ± 0.47 | 2.62 ± 0.15 | 80.1 ± 2.8 | 4.48 ± 0.70 / 3.26 ± 0.67 | 4.25 ± 1.65 | 3.25, 6.00, 5.25, 2.50 |
| No-yaw right | 0.32 ± 0.53 | 2.51 ± 1.28 | 67.2 ± 30.0 | 4.69 ± 0.76 / 2.10 ± 0.45 | 6.88 ± 5.79 | 15.25, 3.00, 3.00, 6.25 |
| No-yaw ahead | 0.14 ± 0.05 | 1.67 ± 0.09 | 43.9 ± 4.9 | 4.11 ± 1.25 / 2.13 ± 0.90 | 4.56 ± 1.16 | 3.50, 6.00, 3.75, 5.00 |
| No-yaw behind | 0.58 ± 1.04 | 3.60 ± 0.90 | 88.3 ± 10.7 | 4.75 ± 1.07 / 2.93 ± 0.67 | 12.31 ± 6.84 | 17.00, 12.00, 17.50, 2.75 |

¹ Each of these three bearings independently gives the displayed values.

| Roadrunner cell | Gate mean ± SD (Hz, n=16 trials) | Within-seed bearing means (Hz, seed order above) | Mean ± SD (Hz, n=4 seeds) |
|---|---:|---|---:|
| Active left | 5.41 ± 0.32 | 5.875, 5.406, 5.000, 5.375 | 5.41 ± 0.36 |
| Active right | 5.83 ± 0.51 | 6.000, 6.156, 5.750, 5.406 | 5.83 ± 0.33 |
| Blind left | 5.41 ± 0.32 | 5.875, 5.375, 5.000, 5.375 | 5.41 ± 0.36 |
| Blind right | 5.80 ± 0.53 | 5.469, 6.125, 5.750, 5.875 | 5.80 ± 0.27 |
| No-yaw left | 5.41 ± 0.32 | 5.875, 5.375, 5.000, 5.375 | 5.41 ± 0.36 |
| No-yaw right | 5.71 ± 0.66 | 5.563, 6.125, 5.281, 5.875 | 5.71 ± 0.37 |

Stage B command rates in seed order 61045001–61045008 were 6.625, 7.500, 2.000, 8.375, 5.375, 7.500, 5.750 and 7.250 Hz. The recomputed decoder span was 6.400586 Hz and the drive ceiling was 1.000.

</details>

## Result (2026-12-10, development seeds 24208–24211; independent review (helper AI, Astra 6.2 high))

**FAIL.** All registered odor, leg-delivery and Roadrunner gates passed. Both yaw gates and both progress gates failed. Values below are mean ± sample SD across four matched seeds unless specified.

Active flies turned left with food on either side. Net yaw at 8 s was +19.47 ± 24.19° with food left and +18.17 ± 14.51° with food right. Active progress averaged −9.05 ± 5.35 mm across bearings. Active minus blind was +5.23 ± 5.43 mm. Active minus no-yaw was −1.03 ± 3.59 mm.

At drives 0 and 0.025, Stage A measured 0.068 ± 0.014 and 0.219 ± 0.029 mm/s (n=3 each). The frozen curve retained the original baseline-subtracted forward speeds, 0 and 0.0037 mm/s (one seed). This affects low-speed interpretation. The anchor uses the unchanged endpoint, 7.115 ± 0.002 mm/s at drive 0.43 (n=3).

Stage B command averaged 6.30 ± 1.99 Hz (n=8). Seed 61045003 gave 2.00 Hz. Its left Roadrunner was inside the gate at 12.5 Hz and its right was below at 6.0 Hz. Both registered eight-seed means passed, 11.13 ± 3.36 and 10.69 ± 3.21 Hz.

Stage C Roadrunner stayed near rest. Active left/right rates were 5.41 ± 0.32 and 5.83 ± 0.51 Hz (n=16 trials each), below the 11.8 Hz anchor setting. Active command averaged 2.55 ± 0.60 Hz, requested speed 2.66 ± 0.60 mm/s and actual speed 2.92 ± 0.57 mm/s. Requests reached the ceiling in 9.20 ± 4.05% of windows.

At release, target-side odor was 13.3 ± 11.2% stronger at either lateral bearing. Over active trials it was 2.49 ± 1.21% stronger with food left and 1.46 ± 1.06% weaker with food right. Right receptor totals exceeded left by 49.4 ± 1.2% and 48.6 ± 1.0%, respectively. Odor reached both sides. Receptor totals did not reverse with food side. Finer timing cues remain possible.

Blind yaw and speed matched across left, right and behind. Three ahead trajectories diverged after foot contact. Only ahead trials had mouth-on-sugar frames. Feeding commands coincided with 172/173 active, 206/208 blind and 326/328 no-yaw contact frames, spanning two trials per arm.

These development trials cannot identify the cause of failed steering, separate the anchor from resting drive, establish leg recruitment above spontaneous firing, or predict held-out performance.