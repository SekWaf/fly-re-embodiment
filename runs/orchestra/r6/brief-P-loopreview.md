# Plan reviewer (Astra 6.2 high, read-only): independent review of docs/tracks/leg-loop-PLAN.md before any scored run
Read AGENTS.md ("Unbiased tests"), docs/tracks/leg-loop-PLAN.md, docs/tracks/steer-pilot-PLAN.md (the design it reuses,
with its Result), docs/tracks/leg-senses-PLAN.md and leg-touch-sweep-PLAN.md Results, runs/leg-loop/ (run.py, queue.sh,
check.py, score.py) and the changed scripts/steer_pilot_*.py, src/fly_reembodiment/leg_feedback.py and the option wiring
in foraging.py/physics.py (git diff). You did not design it. Check rules 1-9, one factor per contrast, the balanced
layouts, the input check for leg afferents (rule 4: are leg afferent spikes checked per side before outcomes?), that the
option is off by default and off-arms are byte-identical to the old behaviour, that pass rules are frozen and not
gameable, n = 4 adequacy (rule 7), and what it cannot show. FINAL message: "Fix first" (exact text), "Optional",
verdict (run / don't run). <= 500 words.
