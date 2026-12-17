# Helper AD (Sol 6.2 high, workspace-write): apply the reviewer's pre-run fixes to the smell-by-Roadrunner trace

Read runs/orchestra/r6/common.md first. Do NOT edit src/. No registered trials, no git commits. Smokes <= 0.2 s only.

The independent reviewer's verdict is in runs/orchestra/r6/answer-AC-tracereview.md (fixes 1-4). Apply all four
exactly as written there, no more and no less:
- In docs/tracks/rrn-smell-trace-PLAN.md add a section "## Pre-run deviations (decided by independent reviewer AC,
  2026-12-10)" ABOVE "## SHA-256 pins", quoting the reviewer's replacement texts; strike through (~~ ~~) the replaced
  plan sentences in place and mark "(replaced, see Pre-run deviations)", as was done in docs/tracks/rrn-rest-PLAN.md.
  Do not change any other plan text.
- Code: runs/rrn-smell-trace/score.py (renamed key, input-gate mean>SD, DM1 and VA2 separately by side, RRN counts in
  both odor conditions and their matched changes under silencing, per-command-cell I_none/I_k/Delta_k with mean, SD,
  n; S and D paired changes reported separately with sign-reversal flag), run.py (memory floor 18.0), queue.sh comment.
  Add fixtures/tests for the revised input gate and the unchanged-D counterexample (baseline S=6,D=0; silenced S=2,
  D=0 -> numeric pass but must appear with the D/S report and must NOT be listed as an interaction carrier claim).
- Rerun all scorer tests and the mock queue check; regenerate the SHA-256 pins for every changed file and the plan.

Report (<= 300 words) as FINAL message and to runs/orchestra/r6/answer-AD-tracefix.md: each fix and where it landed,
test results, new pins.
