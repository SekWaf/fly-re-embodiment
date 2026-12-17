Implemented the opt-in `malecns_mirror_left_orns` setting, the held-still and walking assays, and the headless queue. The queue runs the 1.0 s mirror-off trace comparison first. Stage 2 starts only if Stage 1 passes. [Model and sense wiring](<C:/My Projects (AW)/fly-re-embodiment/src/fly_reembodiment>) · [Runners, scorers, and queue](<C:/My Projects (AW)/fly-re-embodiment/runs/mirror-left-orns>)

The mirror added **474 left ORNs across 43 types**, bringing the sided totals to **1,357 left and 1,343 right**. It added **287,890.33** in absolute synapse weight after splitting. **469** synapses kept their partner on its original side. The report lists left counts before and after, right counts, and both synapse totals for all 53 ORN types. [Per-type mirror report](<C:/My Projects (AW)/fly-re-embodiment/runs/mirror-left-orns/mirror-report.json>)

The full pytest suite passed with **397 tests and 19 subtests**. The copied Stage 2 scorer reproduced the saved baseline gates and group measures. [Mirror tests](<C:/My Projects (AW)/fly-re-embodiment/tests/test_malecns_mirror_left_orns.py>)

All seven 0.2 s `SMOKE` trials completed outside `results/`. Timings are wall seconds per simulated second. [Smoke outputs](<C:/My Projects (AW)/fly-re-embodiment/runs/mirror-left-orns/SMOKE>)

| Held-still arm | Left odor | Right odor | No odor |
|---|---:|---:|---:|
| Mirror off | 12.55 | 12.13 | 16.19 |
| Mirror on | 13.85 | 29.57 | 11.95 |

Held-still timings exclude brain setup. The walking smoke took **31.24** in the simulation loop, **245.84** including setup, and **2,460.57** end to end including the shared-slot wait.

**Plan deviations** None. The 1.0 s gate and both registered stages are pending the queue launch. No commit was made.

From Git Bash at the repository root:

```bash
nohup bash runs/mirror-left-orns/queue.sh </dev/null >/dev/null 2>&1 &
```