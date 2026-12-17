**P1 passes. P2 robustness criterion not met.** Half strength (0.5) was the smallest **tested** dose that qualified. Both higher-dose groups cleared the walking-rate floor in every seed, with no reversal in qualification.

I independently recomputed the bilateral DNa02 rate from the saved spike counts. Each row uses the same 12 seeds. Rates and paired changes are mean ± sample SD in Hz. [Frozen plan](<C:/My Projects (AW)/fly-re-embodiment/docs/tracks/leg-touch-sweep-PLAN.md>)

| Touch strength | DNa02 (L+R)/2 | Paired change from zero touch | Seeds ≥6.1 Hz | P2 |
|---|---:|---:|---:|---|
| 0 | 2.18 ± 0.58 | 0 | 0/12 | Baseline |
| 0.1 | 2.13 ± 0.54 | −0.06 ± 1.00 | 0/12 | Fails |
| 0.25 | 3.14 ± 0.61 | +0.96 ± 1.02 | 0/12 | Fails |
| 0.5 | 11.56 ± 0.70 | +9.38 ± 0.81 | 12/12 | Qualifies |
| 1.0 | 29.25 ± 0.96 | +27.07 ± 1.05 | 12/12 | Qualifies |

Both P1 paired increases exceeded their paired SD and were positive in at least 9/12 seeds. The increase from 0.1 to 0.25 was **1.01 ± 0.63 Hz** (11/12 positive), and from 0.25 to 0.5 it was **8.42 ± 1.01 Hz** (12/12 positive).

Both endpoints exactly reproduced their historical arms in **12/12 seeds each**, including saved trial values and every neuron’s spike count. Both worker repeats matched. Touch-sensor spikes were zero at baseline and increased bilaterally at every step in 12/12 seeds. The scorer recorded all encoder checks passing. [Score](<C:/My Projects (AW)/fly-re-embodiment/runs/leg-touch-sweep/score.json>)

**Corrections to the draft**

- “Near 2–3 Hz” describes the low-dose means. Calling them equivalent to joint sensors alone overstates the evidence. The quarter-dose increase over baseline fell just below its paired SD.
- “Threshold-like” describes the steep rise between quarter and half strength. Intermediate doses were untested. The 6.1 Hz benchmark was the lowest of five walking recordings.
- AN03A008 was silent at 0 and 0.1. At 0.25 it fired on the left in 12/12 seeds and on the right in 1/12. Establishing it as a relay requires selectively blocking it.
- Mean left firing exceeded right at every dose, including 11/12 seeds at baseline. Without mirrored input, this is descriptive. One held-still trace with fixed joint-sensor scales cannot establish steering or generalize to free walking.

**Summary for a non-programmer**

On one replayed walking sequence, the simulated turn cells cleared the lowest recorded walking rate at half and full touch strength. At quarter strength or below, every run fell short. That shows sensitivity to the borrowed setting. The experiment leaves the real touch strength unknown, so a factor-of-two accuracy claim is unwarranted. The most useful next step is to measure the corresponding front-leg bristles during walking and replay those measured signals.