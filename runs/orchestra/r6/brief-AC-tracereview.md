# Helper AC (Astra 6.2 high, read-only): independent pre-run review of the smell-by-Roadrunner trace

Read runs/orchestra/r6/common.md and AGENTS.md ("Unbiased tests", nine rules) first. You did not design or build this
test. Review it once, before any registered trial runs.

Inputs: docs/tracks/rrn-smell-trace-PLAN.md (plan + Builder notes + SHA-256 pins), runs/rrn-smell-trace/
(anatomy.py, run.py, score.py, queue.sh, fixtures/tests, results/anatomy.json, any check-trial output), the predecessor
docs/tracks/rrn-rest-PLAN.md (Result) and runs/rrn-rest/ code it reuses, runs/orchestra/r6/answer-AB-tracebuild.md.

Check:
1. The plan against the nine rules (one factor at a time, controls, isolate-before-cause, input arrives, plan first,
   n and spread, what it cannot show). Is the Stage 1 -> Stage 2 candidate hand-off mechanical and free of
   result-dependent choices? Is anything a hidden push into brain cells with no real source (owner rule)?
2. Code matches plan: seeds, arms, 2 s window, odor levels, resting_firing settings, silencing (every cell of the type,
   both sides; silenced cells truly emit nothing), relay and inhibitory-cell definitions, R/S/D/I formulas, candidate
   rule and tie-break, pass rule thresholds and boundaries, INVALID paths. Verify the pins match the bytes on disk.
3. Anything that would make a PASS or FAIL meaningless (e.g. the interaction metric dominated by one cell, silencing a
   type that also carries the smell input itself, a candidate that is upstream of the DM1/VA2 input check).

Output: a verdict READY or NEEDS FIXES. For each needed fix, give the exact replacement text or code change, labelled
as a "pre-run deviation decided by the independent reviewer" if it changes the plan. Do not edit files. Keep it under
700 words. Write it as your FINAL message (the orchestrator saves it to runs/orchestra/r6/answer-AC-tracereview.md).
