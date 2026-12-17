# Leg-sense replay build

## Files

- `src/fly_reembodiment/leg_senses.py` binds exact MaleCNS types to legs and encodes 20 ms windows. I digitized the four thick mean curves in Figure 5D at 14 angles. The code identifies the measured shapes and borrowed rates. [Mamiya et al. (2018), Fig. 5D](https://faculty.washington.edu/tuthill/docs/mamiya_2018.pdf#page=9)
- `tests/test_leg_senses.py` checks binding counts, hook direction and threshold, claw history, the touch train, and the off default.
- `scripts/leg_senses_run.py` replays the traces in the held-still MaleCNS assay. Odour, wind, and DNa02 drive are zero. It saves per-trial counts and yaw, whole-brain counts, and the full workers’ input rates and repeat.
- `scripts/leg_senses_score.py` independently computes expected Hz from the capture and the pinned annotations, gates the contrasts, and reports paired statistics and per-cell afferent counts by subtype and side.
- `runs/leg-senses/queue.sh` starts the two seed shards 120 seconds apart and then invokes the scorer. Bash syntax check passed. The queue has not been started.

## Verification

- Encoder tests reported `8 passed in 1.60s`.
- The scorer’s `--dry-run` covered eight synthetic scenarios, including both P3 orientations, every prediction failure branch, movement attribution, and unreadable results. The full scorer CLI also processed 108 synthetic trial rows and two repeat rows.
- The independent Hz check agreed on all nine arms using the captured traces, verified the exact channel swap, and rejected an injected 1 Hz error. The largest straight-trace left/right gaps were 0.263° in mean FeTi angle and 3.03 percentage points in contact duty.

## Smoke

Worker 1, seed 169, straight replay, 0.2 s. Available memory at start was 34.84 GiB. Counts below were independently reproduced from the saved 166,701-cell NPZ.

| Afferent class | Left spikes | Right spikes |
| --- | ---: | ---: |
| Hook | 118 | 179 |
| Claw | 56 | 52 |
| Club | 282 | 264 |
| Touch | 1,258 | 853 |

DNa02 was 7/3 left/right, AN04B003 was 0/0, AN03A008 was 7/4, and mean decoder yaw was +29.97°/s. This single engineering observation supports no prediction or causal inference. Artifacts are in `runs/leg-senses/smoke/`.

## Plan and implementation choices

The plan was revised during the build. I followed the reviewed nine-arm version, retaining the seven named arms and adding exact unilateral mirrors. Standing repeats the first capture sample with zero velocity. The revised scorer treats P2 and the captured turns descriptively, and the 18 GiB floor applies to both workers. The straight smoke uses the same replay in both versions.

Replay reads one tuple at the start of each 20 ms window. Contact edges between samples can be missed. A foot already planted on the first sample has no observed onset. Claws with no prior direction use the mean of their two branches. The closed-loop default remains off.

Windows file permissions blocked the first two launch attempts before brain simulation. Four byte-identical trace copies in `runs/leg-senses/replay-input/` let the launch use the shared lock and preserve the capture data.
