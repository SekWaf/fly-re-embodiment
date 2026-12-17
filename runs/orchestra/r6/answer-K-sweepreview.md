## Fix first

**Replace P1.** The known endpoints can produce a positive Spearman correlation even if all three reduced doses give identical firing.

> P1 tests for a graded response among reduced doses. Use DNa02 (L+R)/2 Hz. For each adjacent pair among k = 0.1, 0.25 and 0.5, subtract the lower-dose rate from the higher-dose rate within each seed. P1 passes if both contrasts have a mean greater than their paired SD and each is positive in ≥9/12 seeds. Otherwise P1 fails. Report five-level Spearman correlations descriptively.

**Replace P2.** A fourfold reduction is a sensible sensitivity check. The 6.1 Hz cutoff is the minimum of five recordings. Even the known full-dose mean exceeds their 26.3 Hz maximum (29.25 Hz, SD 0.96, n = 12).

> P2 tests whether firing clears the observed walking-rate floor under fourfold attenuation. A dose qualifies if ≥9/12 seeds reach 6.1 Hz and its mean paired increase over k = 0 exceeds the SD of those increases. Call the floor robust to fourfold attenuation on this trace if k = 0.25, 0.5 and 1 all qualify. Otherwise report which doses qualify and whether crossings are nonmonotonic. Report the smallest qualifying tested dose. Interpret 6.1 Hz as a lower benchmark only.

**Add to Input checks and Execution.**

> Before scoring outputs, independently verify each window’s encoder rates against the frozen reference. Each mapped front-leg SNta29 rate must equal k times its reference rate to rounding, with all other rates unchanged. At k = 0 require zero encoder drive. Retain the actual bilateral spike, endpoint and repeat checks. Label post-result changes as deviations. An independent reviewer checks results against this plan before any success or causal claim.

## Optional

Report paired differences for every dose versus zero with n, SD and SE. Reusing 169–180 is appropriate for matched exploration and endpoint reproduction. Reserve 181–192 for a separately frozen final test.

Rules 1–3 and 5 are satisfied for bilateral firing. The replay is held still, touch has an off arm, and there is no target. Keep L−R and yaw descriptive without a mirror. Rule 8’s single-trace and borrowed-scale limits are appropriate. The edits address rules 4, 6, 7 and 9.

**Verdict — don’t run the current draft.**