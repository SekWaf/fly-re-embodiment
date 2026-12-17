# Body-only leg traces for D-FLY-7

Run from the repository root in PowerShell.

```powershell
$env:PYTHONPATH = 'src'
& .venv/Scripts/python.exe -B scripts/capture_leg_trace.py --seed 0
```

Each arm starts a fresh headless FlyGym body on a flat floor. After FlyGym’s 0.05 s warmup, the script discards 0.5 s under the arm’s command. Samples are **1 ms** apart (10 physics steps), starting at 0.001 s. Short contacts can fall between samples.

| File in `runs/leg-trace/` | L/R drive | Retained s | Rows | Bytes | Wall s |
|---|---|---:|---:|---:|---:|
| `stand.npz` | neutral hold | 2 | 2,000 | 1,816,042 | 6.93 |
| `straight.npz` | 1.0/1.0 | 3 | 3,000 | 3,717,101 | 65.44 |
| `left.npz` | 0.3/1.0 | 3 | 3,000 | 3,758,150 | 50.19 |
| `right.npz` | 1.0/0.3 | 3 | 3,000 | 3,759,288 | 50.66 |

Capture and save took 173.22 s total. Minimum observed available RAM was 35.48 GiB.

## Capture checks

| Arm and compared legs | Mean FeTi (rad) | Contact duty (%) | Same-time angle RMS (rad) | Contact agreement (%) |
|---|---:|---:|---:|---:|
| Straight LF/RF | 1.3875/1.3887 | 52.0/51.9 | 0.566 | 4.2 |
| Straight LM/RM | 1.0994/1.0986 | 55.3/58.4 | 0.198 | 13.7 |
| Straight LH/RH | 1.3567/1.3613 | 87.9/86.6 | 0.714 | 74.4 |
| Left LF / Right RF | 1.4664/1.4663 | 75.2/76.0 | 0.192 | 52.9 |
| Left LM / Right RM | 1.0611/1.0609 | 84.4/84.7 | 0.068 | 69.8 |
| Left LH / Right RH | 1.2540/1.2538 | 90.5/90.1 | 0.246 | 80.6 |
| Left RF / Right LF | 1.3977/1.3976 | 46.7/46.5 | 0.507 | 27.0 |
| Left RM / Right LM | 1.0971/1.0970 | 54.0/53.4 | 0.182 | 26.6 |
| Left RH / Right LH | 1.3344/1.3342 | 89.5/90.6 | 0.605 | 81.0 |

Duty counts frames with any ground contact on the leg. All six standing legs had 100% duty with 5.15 × 10⁻¹⁰ mm maximum thorax XY excursion. Straight displaced +41.68 mm in X and +7.71 mm in Y. Turn headings changed by +7.364 and −7.368 rad. Swapped turn means differed by at most 0.00025 rad and 1.1 percentage points. The time-aligned turn traces differed. All sampled contacts were on tarsus5.

**Observation, not a test.** An independent reviewer reproduced the checks. One matched seed leaves seed-to-seed variability and neural responses unmeasured.

## NPZ fields

- Time and metadata: `time_s`, `sample_interval_s`, `physics_timestep_s`, `discarded_settling_s`, `seed`, `drive_left_right`, `behavior`.
- Axes: `leg_names` (LF, LM, LH, RF, RM, RH, stored lowercase), `joint_names` (6 × 11, including passive hinges), `segment_names` (tibia, tarsus1–5).
- Time series: `joint_angle_rad`, `joint_velocity_rad_s` (time × leg × joint), `feti_angle_rad`, `feti_rate_rad_s` (time × leg, positive rate extends), `contact` (boolean, time × leg × segment), `contact_force_xyz_un` (world XYZ in µN), `body_position_mm` (thorax XYZ), `body_heading_rad` (wrapped yaw). [FlyGym 2.1.0 force units](https://neuromechfly.org/2.1.0/tutorials/1b_advanced_model_composition/)
