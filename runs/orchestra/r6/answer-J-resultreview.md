## Corrections and verdicts

1. **(a) P1 holds.** I independently recalculated all nine arms from the two workers’ saved trial rows, matched them to the logs, and excluded the two identical repeat trials. Across 12 matched seeds, straight minus off was **+29.19 ± 0.98 Hz** and straight minus stand was **+29.22 ± 0.97 Hz** (mean ± paired sample SD). Both differences were positive in **12/12** seeds. Straight exceeded the frozen 5 Hz threshold, and the comparison with stand supports an effect of replayed movement. The straight mean of 29.25 Hz was **above the highest** of the five real walking recordings (median 19.91 Hz, range 6.14–26.25). [Worker 1 rows](<C:/My Projects (AW)/fly-re-embodiment/runs/leg-senses/w1/trials.json>) · [Worker 2 rows](<C:/My Projects (AW)/fly-re-embodiment/runs/leg-senses/w2/trials.json>) · [Recording benchmark](<C:/My Projects (AW)/fly-re-embodiment/docs/tracks/dna02-measured-rates.md>)

   | Replay arm | DNa02 mean across sides, Hz ± SD |
   |---|---:|
   | Off | 0.056 ± 0.109 |
   | Stand | 0.028 ± 0.065 |
   | Straight | 29.25 ± 0.96 |
   | Straight, touch only | 30.38 ± 0.60 |
   | Straight, hook/claw/club only | 2.18 ± 0.58 |
   | Left only / right only | 17.06 ± 0.72 / 11.61 ± 0.61 |
   | Left-turn / right-turn trace | 29.75 ± 0.75 / 28.60 ± 0.99 |

2. **(b) Touch alone reproduced the full response at the chosen scale.** “Almost all comes from touch” implies an additive share. Touch alone actually exceeded the combined mean. The 280 Hz peak was measured in one femur bristle and **borrowed** for the mapped front-leg bristles. Their precise location and whether foot contact deflects them as assumed are **unverified**. [Frozen plan](<C:/My Projects (AW)/fly-re-embodiment/docs/tracks/leg-senses-PLAN.md>)

3. **(c) P3 is correctly “not readable.”** The frozen rule required each stimulated-side sensor class to increase firing over stand. Claw spikes instead **decreased in 12/12 pairs** on each side, by 148 ± 35 spikes on the left and 166 ± 27 on the right per three-second trial. These were the only failed input checks. A position sensor can fire steadily at the standing angle and less during movement. The failed check establishes that total claw firing did not increase. It leaves claw position encoding unresolved.

   Descriptively, the DNa02 difference and decoded yaw switched sign in **12/12 matched pairs**. Left-only replay gave L/R **33.42 ± 1.52 / 0.69 ± 0.41 Hz**, yaw **+124 ± 7°/s**. Right-only gave **0.39 ± 0.58 / 22.83 ± 1.62 Hz**, yaw **−86 ± 9°/s**. The left response was larger. With exactly exchanged leg traces, stimulated-side touch spikes above stand averaged **19,213 ± 145 / 15,132 ± 98** (L/R), while hook spikes averaged **1,889 ± 52 / 2,652 ± 51**. The mapped cell IDs independently confirm **47/37 touch cells and 25/36 hook cells**. How much those counts explain the output asymmetry remains open. [Scorer output](<C:/My Projects (AW)/fly-re-embodiment/runs/leg-senses/score.json>)

4. **(d) P2 is descriptive.** Straight replay had a leftward signal in 12/12 seeds for both DNa02 L−R (**+7.39 ± 1.82 Hz**) and decoded yaw (**+26.77 ± 7.13°/s**). The planned increase in absolute imbalance over off was **+7.28 ± 1.80 Hz**. The body was held still throughout.

5. **Single next test.** Pre-register a matched straight-replay test that varies only touch amplitude from zero through reduced levels to the borrowed scale. Verify touch spikes and score the same DNa02 endpoint. This directly tests how strongly the main finding depends on its least certain input.

**Summary for the owner.** Replaying three seconds of walking leg signals made the model’s steering cells fire slightly faster than the highest of five real walking recordings. Front-leg touch alone reproduced that response, using a contact signal borrowed from one bristle. Switching the moving legs from left to right reversed the steering signal every time, but the planned direction test remains unresolved because the position sensors fired less than during standing. The replay shows what the model’s wiring can carry. Whether real flies use touch this way, and whether the simulated fly would actually turn during walking, remain open.