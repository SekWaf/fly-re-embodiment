**Both intervention summaries are numerically correct.** I recomputed \(X\) from the six signed wind-angle values in each JSON, then calculated 95% t intervals across four matched fits of one connectome. All per-brain values and both paired FC3 comparisons reproduce. No arm meets the planned 8°/s rule. (`mb_test.py:28–32`, `gp_test.py:29–33`, `mb_stats.py:4–9`)

| Arm | Mean X, °/s [95% CI] | Paired difference from FC3 |
|---|---:|---:|
| As fitted | 0.07 [−4.95, 5.08] | |
| Six MBON types | 0.11 [−5.15, 5.38] | |
| Random cells | 0.27 [−4.60, 5.14] | |
| AD1b2 | 0.23 [−5.00, 5.45] | |
| MBONs + AD1b2 | 0.19 [−5.25, 5.64] | |
| FC2B + hDeltaH off | 0.17 [−5.74, 6.08] | 0.27 [−1.93, 2.47] |
| FC2A off | −1.29 [−3.39, 0.82] | −1.19 [−6.01, 3.63] |
| FC3 control off | −0.10 [−4.36, 4.17] | |

**Holds and state copying check out.** All arms share sensory and EPG heading clamps. The 16 selected MBON cells receive type-specific rest rates in clean wind and rest plus the recorded change in vinegar. Their cell-weighted means are 19.0 and 30.9 Hz. AD1b2 runs freely in clean wind. Vinegar clamps each cell to its own pre-odor baseline plus 18.7 Hz, preserving any baseline asymmetry. The goal arms silence exactly 36, 18 and 36 selected cells respectively in both conditions. The shallow copies are safe here: voltage and slow-state updates allocate new tensors, and 14-column batches bypass the split wrapper. (`mb_test.py:6–26`, `gp_test.py:9–27`, `with_ring.py:26–28`, `repair.py:31–40`, `ratemodel.py:178–190`)

The plans precede their results in Git. Mirrored inputs arrive in the companion replay: bilateral odor receptors rise from 7.7 to 13.9 Hz and wind receptors swap sides. Both intervention scripts discard that sensory readback. Random controls are count-matched but side-unbalanced (7/9 MB controls, 22/14 FC3). Blank class does not establish “never-recorded.” (`tw_on_Q.log:3–8`, `tw_on.py:7–13`, `mb_test.py:7`, `gp_test.py:9`)

**PASS WITH CORRECTIONS**, most important first.

1. **Limit the negative result to the planned average.** Averaging can hide genuine conditional responses: Q34 reaches +17.17°/s at one heading with both holds. Constant clamps also erase natural timing. The interventions failed to rescue the mean turn; a causal contribution remains possible. (`mb_test.json:2294`, `mb_test.py:12–16,29–31`)
2. **Remove “only” and “nearly all” through PFL3.** Its direct contribution to DNa02 is −0.49 of −1.05 in Q33. Other inputs contribute, including to DNa01. Negative PFL3 soma-side contrast is anatomically consistent with upwind steering because PFL3 crosses to DNa02. The actual DN score is **positive** upwind. The goal-part statistic measures harmonic alignment in vinegar at ±45° and ±90° only. It cannot assign a behavioral turn or establish cancellation. The phase shifts likewise support partial compass tracking. (`sw_read_Q.txt:45–52`, `cx_model.py:420–422`, `sw_goal_parts.py:11–15`, `sw_phase.txt:2,9,17–21`)
3. **Narrow the descending-cell claim.** Zero of 472 bilateral types passed the same-sign 1-Hz interaction rule across all four fits in either set. Four frozen types and one repaired type exceeded threshold in individual fits. Population, unilateral and transient signals remain open. (`sw_dn.py:6–14`, `sw_dn.txt:2,29`)
4. **Qualify the recordings and stage summary.** Siliciano excludes slope 1 under both analyses. Both intervals cross the planned 0.25 cutoff, so current-heading tracking remains undecided. Matheson measured first-five-second orientation, not first-turn dynamics. Frozen stage counts reproduce, but AD1b2 also fails early, MBON12/13 have low nonzero rates, and repaired FB5AB and hDeltaK also fail. (`left-out-connections-PLAN.md:12–14,25–28`, `smell-wind-trace-PLAN.md:53–54,97–99`, `sw_read_l.txt:8–10`) [Matheson et al., Fig. 6H](https://www.nature.com/articles/s41467-022-32247-7#Fig6)