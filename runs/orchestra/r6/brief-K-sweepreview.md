# Plan reviewer (Astra 6.2 high, read-only): review docs/tracks/leg-touch-sweep-PLAN.md before any run
Read AGENTS.md ("Unbiased tests"), the plan, docs/tracks/leg-senses-PLAN.md (incl. Result), runs/leg-senses/score.json,
src/fly_reembodiment/leg_senses.py. You did not design it. Check rules 1-9, whether pass rules are fixed and fair,
whether reusing seeds 169-180 is acceptable here (rule 7: held-out seeds are for the final test only; 181-192 are held
out), and whether the "robust" threshold is sensible. FINAL message: "Fix first" (exact replacement text), "Optional",
verdict (run / don't run). <= 400 words.
