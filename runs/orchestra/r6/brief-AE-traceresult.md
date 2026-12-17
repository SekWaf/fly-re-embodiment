# Helper AE (Astra 6.2 high, read-only): independent result review of the smell-by-Roadrunner trace

Read runs/orchestra/r6/common.md and AGENTS.md ("Unbiased tests") first. You did not design, build or run this test.

Inputs: docs/tracks/rrn-smell-trace-PLAN.md (frozen plan, pre-run deviations, pins), runs/rrn-smell-trace/ (code,
queue.log, results/stage1/score.json + candidates.json, results/stage2/score.json if present, per-trial JSON and npz).

Do:
1. Verify the SHA-256 pins against the bytes on disk (note CRLF/LF if relevant) and that no registered file changed.
2. Recompute independently from the per-trial files (your own short script reading them; do not import score.py):
   input checks, Stage 1 replication of I (four-cell mean), the candidate list, and if Stage 2 ran: baseline
   replication, Delta_k per candidate, pass rule, S/D paired changes, warnings, per-command-cell breakdown. Report any
   mismatch with score.json.
3. Write the Result section text for the plan (<= 350 words, plain English, mean +- sample SD and n for every number,
   verdict per the frozen rules, exactly what it can and cannot show, no causal claim beyond the frozen wording; which
   cell types were silenced and what they are, as far as the files say).

Output as your FINAL message: verdict line (scores correct / errors found), mismatches if any, then the Result text
under a heading "## Result (2026-12-10 ...; independent review ... (helper AE, Astra 6.2 high))". Do not edit files.
