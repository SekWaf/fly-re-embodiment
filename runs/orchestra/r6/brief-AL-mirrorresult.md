# Helper AL (Astra 6.2 high, read-only): end-of-task independent check, mirrored left smell cells (D-FLY-11 A)

Read runs/orchestra/r6/common.md and AGENTS.md ("Unbiased tests") first. You did not design, build or run this.
Owner rule 2026-12-10: this is the one independent check for the task; be thorough.

Inputs: docs/tracks/mirror-left-orns-PLAN.md (plan + pre-run amendment), commit 75b9df9 (build: src/fly_reembodiment
malecns.py mirror_left_orns, foraging.py, orn.py, parts.py; tests/test_malecns_mirror_left_orns.py),
runs/mirror-left-orns/ (stage1.py, score1.py, walk.py equivalence, queue.log, mirror-report.json, results/).
Background: docs/tracks/smell-sides-audit.md.

Do:
1. Check the build does what the plan says (cell choice rule, mirrored wiring, copies driven by left odor and 8 Hz rest,
   counted as left; mirror-off byte-identical). Report any defect that could change the result.
2. Recompute Stage 1 independently from the saved per-run outputs (own short script; do not import score1.py):
   input check, PN_L/PN_R, I_left, I_right, A, |A| per arm, paired |A| reduction, DNa02; verdict by the frozen rule.
3. The orchestrator noticed (verify, don't trust): with mirror off, |A| was already 0.155 +- 0.114 (under the 0.2
   limit), so the rule could only pass through the "reduction beyond SD" clause; and a different asymmetry remains:
   right-antenna smell evokes ~94 PN spikes in total vs ~35 for left-antenna smell (mirror on; off 83 vs 23), mostly
   via strong left-side PN responses to right smell. Confirm or correct, and say whether the PN measure (tens of
   spikes per 1.5 s) had enough signal to test the question.
4. Write the Result section for the plan (<= 300 words, plain English, mean +- sample SD and n for every number,
   verdict per the frozen rule, what it can and cannot show).

Output as FINAL message: verdict line (scores correct / errors found), build defects if any, then the Result text
under "## Result (2026-12-10 ...; independent review (helper AL, Astra 6.2 high))". Do not edit files.
