# Helper AB (Sol 6.2 high, workspace-write): build the smell-by-Roadrunner trace (held still)

Read runs/orchestra/r6/common.md and AGENTS.md first. Do NOT edit anything under src/ (the `resting_firing` option and
type silencing already exist). You may run 0.2 s smokes and, for checks, at most one 2 s brain trial at a time (free RAM
>= 18 GB). Do not run the registered Stage 1 or Stage 2 trials; the orchestrator launches them. No git commits.

Plan to implement: docs/tracks/rrn-smell-trace-PLAN.md (read fully), plus the finished predecessor
docs/tracks/rrn-rest-PLAN.md and its code runs/rrn-rest/{run.py,score.py,queue.sh}. Do not change the new plan's pass
rules or seeds; if something cannot be done as written, say so in your report and in a "## Builder notes" section.

## Tasks
1. runs/rrn-smell-trace/anatomy.py: from the pinned MaleCNS graph (same loader and FastBrain sign as rrn-rest), write
   results/anatomy.json with (a) the command cells (DNg100 L/R 10045/10056, DNg97 L/R 13805/230783), (b) the relay
   list per the plan (positive-sign 1-2 hop paths from RRN 558868/525015 to command cells, each edge >= 5 synapses),
   (c) every inhibitory cell (negative sign) with >= 5 synapses onto any command cell or relay, with its type, side,
   transmitter and synapse count onto command cells + relays. Fixed before any registered trial.
2. runs/rrn-smell-trace/run.py: rrn-rest trial logic (reuse/import, do not modify rrn-rest files) with options for
   stage (1 or 2), RRN hz {0,6}, smell {none,both}, silence type (none or a type name; silence every cell of that type
   in the simulated graph, both sides; record the silenced ids; mirrored-missing rule: report if a type is one-sided).
   Save per trial: the rrn-rest JSON fields plus the full per-cell spike-count vector (npz, int32) and the order of
   cell ids (once).
3. runs/rrn-smell-trace/score.py: `stage1` computes the plan's input checks, replication, per-cell R/S/D/I, relay
   table, candidate rule and top-3 types -> results/stage1/score.json and results/stage1/candidates.json (empty list
   if none qualifies, plus the M2 relay report). `stage2` reads candidates.json and computes the plan's checks, baseline
   replication, Delta_k, pass rule, non-specific warnings -> results/stage2/score.json. Verdicts PASS/FAIL/INVALID per
   the plan. Test both on synthetic fixtures (pass, fail, missing/failed input -> INVALID, missing trial -> INVALID,
   no candidates -> stage 2 skipped) under tests/ or runs/rrn-smell-trace/fixtures.
4. runs/rrn-smell-trace/queue.sh: stage 1 (64 trials), score stage1, then stage 2 only if candidates.json is non-empty
   and stage 1 replicated, then score stage2. At most 3 brains in parallel, staggered ~2 min, check free RAM >= 16 GB
   before each start; clean-directory check; resumable (skip finished trials).
5. One 2 s check trial (stage 1, 6 Hz, both, seed 211 - not a registered seed) to confirm the npz vector sums match the
   group counts and timing per trial. Report wall time per trial.
6. Append "## Builder notes" (anatomy summary: relay count and top relays, inhibitory list size and top 10 by synapses;
   choices; deviations) and "## SHA-256 pins" (plan bytes before that heading, anatomy.py, run.py, score.py, queue.sh,
   results/anatomy.json) to docs/tracks/rrn-smell-trace-PLAN.md.

Report as FINAL message (<= 600 words) and to runs/orchestra/r6/answer-AB-tracebuild.md.
