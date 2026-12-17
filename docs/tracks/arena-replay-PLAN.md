# Arena odour contrast replay

## Question

Does the current MaleCNS brain request a turn toward the antenna receiving stronger odour at concentrations and contrasts taken from four archived walking paths? Does the yaw command reverse when the two inputs swap?

## Stimulus and arms

- Use `runs/hungry-pilot/active-24000` through `active-24003`, one clip per `trace.jsonl`. Read only `input_time_s` and the raw left/right concentrations in `odor`. The first sample represents `[0, 0.02)` s. Require a complete, regular 0.02 s grid. Select the 100 consecutive samples with the greatest arithmetic mean across time and both antennae. Break ties by earliest start. Use the highest-mean rule requested in the brief. Freeze and record the exact starts and source hashes before a neural trial.
- Hold the preparation still with no body or external food position. The stimulus layout is the pair of concentrations at the antennae. `native-stronger-left` gets `(max(L,R), min(L,R))` at each step and `stronger-right` gets its exact mirror. This preserves each sample's measured bilateral mean and absolute contrast, including their temporal variation. If the original paths switch stronger side within a clip, this procedure rectifies that sign. `equal` gets the instantaneous mean on both sides and `air` gets `(0,0)`. Every clip has the same allocation to left and right. Ahead/behind target layouts apply to a spatial arena test. This preparation has no target bearing or heading-dependent input.
- Use the current measured ORN and MaleCNS defaults with the config in `runs/hungry-pilot/active-24001/manifest.json`, including the current CB0683 mirror and measured humidity/heat fix. Apply no diagnostic wiring edits. Restore the same starting brain state, measured ORN state, and yaw filter for every trial. Reuse the assay convention `_seed(10000 + seed)`. Precede all four arms for a clip with 0.20 s clean air, then present 2.00 s of the assigned stimulus. Use the same settings and start state in both workers.
- Run each arm at each seed 105–112 per clip (8 matched pairs, 128 scored trials). These are development seeds for the planned replay. Keep the separate final closed-loop holdout seeds reserved. Worker 1 uses clips 24000/24001 and worker 2 uses 24002/24003. Each worker repeats its first trial for exact all-cell counts and yaw reproducibility, outside scoring. The optional software smoke allowance is one brain trial at seed 104, clip 24000, stronger-left, first 0.20 s only, no pre-history, no repeat. Run it only with at least 18 GB available RAM and no competing brain job. Its counts provide a plumbing observation only.

Frozen stimulus input was extracted before neural runs. `runs/arena-replay/clips.json` holds the 100 raw pairs per clip and the SHA-256 of each source trace.

| Clip | Start sample | Input start (s) | Input end, exclusive (s) |
| --- | ---: | ---: | ---: |
| 24000 | 444 | 8.88 | 10.88 |
| 24001 | 197 | 3.94 | 5.94 |
| 24002 | 944 | 18.88 | 20.88 |
| 24003 | 253 | 5.06 | 7.06 |

## Readouts and scoring

- Save all neurons’ replay-window counts in trial order and their IDs. Report ORN counts by antenna, DNa01 and DNa02 counts by side, and their combined counts. Use the same per-step measured DNa01/DNa02 yaw decoder and filter as the walking body. Yaw is the mean unrounded request in deg/s over the 2 s replay, positive for left, negative for right. The pre-history updates the filter. Score the replay window only, so late spikes can contribute less to the mean due to filter lag.
- Check receptor output before judging yaw. In each directional arm, the stronger side must have more ORN spikes than the weaker side on the matched-seed mean. Also verify each side's intended response against its own equal control. The stronger side's mean must rise and the weaker side's mean must fall. Check equal against air for positive evoked ORN spikes on both sides. Use sums over the same annotated receptor populations in all arms. Report mean and sample SD over the eight seeds for raw counts, the strong-minus-weak count and all within-side comparisons. Across-side raw counts are sensitive to unequal receptor-population sizes, so show their outcome separately from the within-side comparisons.
- For each directional arm calculate the eight seed-matched differences in mean decoded yaw versus `equal`. Require `abs(mean(differences)) > sample SD(differences)` for each arm. Also require absolute yaw `mean(left arm) > 0` and `mean(right arm) < 0`. Report the seed count, mean and sample SD for arm yaw, turn-cell counts, and paired contrasts. A clip passes only when the input checks and both yaw conditions pass. Overall pass requires at least three of four passing clips. Missing or duplicate trials, a failed repeat, or inconsistent result metadata invalidate scoring.
- No sign flip or a flip restricted to the highest-contrast clips counts against the proposed response at the sampled contrasts. Report each clip independently and its mean absolute contrast for context. A receptor check failure blocks a directional interpretation for that clip. Treat a failure to exceed the paired SD as uncertainty at this trial count, and report the sign outcome separately.

## Limits and review

These selected windows represent the strongest sustained exposure on each archived path. They cannot establish sensitivity throughout the arena, whether the stronger antenna points toward food, whether the fly physically turns or finds food, whether the result generalizes to held-out tracks or real flies, or the underlying neural pathway. The air pre-history and fixed stronger-side assignment differ from the archived exposure history. Side differences in receptor population size can prevent the raw receptor gate from passing even when each side responds in the intended direction. An independent agent must review the frozen plan and completed results against the project rules before reporting a directional success or causal claim. Record subsequent changes as deviations.

## Amendment 1 (orchestrator, 2026-12-07 01:55 PT; runs in progress, no result read)
After an independent plan review, three scoring changes are made before scoring:
1. The cross-side receptor gate (stronger side more ORN spikes than weaker side) is descriptive only: the right
   side has 1343 labelled receptors vs 883 left, so raw counts cannot be compared across sides. The input gate is
   the two within-side checks (stronger side above its own "equal" count; weaker side below its own "equal"
   count), each requiring a positive paired mean larger than its sample SD (rule 7). If the receptors do not pass
   this at the arena's small contrasts (about 0.25-0.5% of the mean), the clip is reported as "input too small to
   test", which is itself a finding.
2. Each arm's yaw shift from "equal" must point toward the stronger side (sign check), not only exceed its SD.
3. Added the swap contrast (rule 2): per-seed yaw in stronger-left minus stronger-right must be positive and larger
   than its SD. A clip's yaw passes only if the swap contrast and both arms' checks pass.
Seeds 105-112 are development seeds; the held-out seeds for the final test are 24100-24111 (closed loop).


## Result (2026-12-07 03:27 PT; seeds 105-112, n=8 per clip and arm; replicate checks identical)
Scorer: summary.json (Amendment 1 rules). Pre-set decision: **FAIL, 0/4 clips** (input checks pass in all 4).
| clip | stronger-left yaw | stronger-right yaw | equal | swap contrast L-R (SD) |
|---|---|---|---|---|
| 24000 | +7.36 (3.91) | +5.54 (3.44) | +1.46 (6.71) | +1.82 (3.64) |
| 24001 | +3.64 (5.25) | +0.07 (6.87) | +2.24 (4.46) | +3.57 (6.40) |
| 24002 | +5.23 (6.37) | +4.54 (5.18) | +3.11 (8.65) | +0.69 (5.04) |
| 24003 | +1.38 (6.66) | +7.15 (7.65) | +0.66 (7.69) | -5.77 (12.79) |
deg/s, mean (SD), positive = left; air +0.12 (0.67) in every clip.
Receptors: the stronger side rises above its own "equal" count and the weaker side falls below it, beyond SD, in
every clip; these shifts are only ~0.2-0.9% of the equal-arm count.
Reading (independently reviewed, wording corrected): no clip shows a swap contrast larger than its SD; the sign is
right in 3 of 4 and reversed in 24003. No left/right comparison was detected at 8 seeds per clip and contrasts of
about 0.5%. Odour switches on mostly LEFT turn requests (7 of 8 directional-arm means positive, pooled about +4.4
deg/s vs +0.1 in air); the equal-smell arm leans left only weakly (+1.9, SE 1.2, pooled 32 trials), not established.
Cannot show: absence of a small effect (swap SE ~1.3-4.5 deg/s); whether larger contrasts work; closed-loop
behaviour; real flies; the rectified stronger side and air pre-history differ from the archived exposure.
