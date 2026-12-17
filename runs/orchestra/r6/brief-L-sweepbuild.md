# Builder (Sol 6.2 medium, workspace-write): touch-strength sweep runner + frozen scorer
Read runs/orchestra/r6/common.md, docs/tracks/leg-touch-sweep-PLAN.md (THE spec; a plan review may add fixes to the
file while you work - re-read it before finishing), scripts/leg_senses_run.py, scripts/leg_senses_score.py,
src/fly_reembodiment/leg_senses.py. Do not change existing defaults or the encoder's behaviour at scale 1; add only an
optional touch multiplier (default 1.0) if the encoder needs it. No commits.
Build scripts/leg_touch_sweep_run.py (arms k = 0, 0.1, 0.25, 0.5, 1.0 on the straight trace; seeds 169-174 worker 1,
175-180 worker 2; one repeat per worker; save per-trial rows like leg_senses_run), scripts/leg_touch_sweep_score.py
(frozen; implements the plan's checks and predictions exactly, including exact per-seed reproduction against
runs/leg-senses/w1,w2 trials.json for k = 0 and k = 1; --dry-run on synthetic data covering every verdict branch), and
runs/leg-touch-sweep/queue.sh (2 workers, 2 min stagger, then scorer). Run one 0.2 s smoke (free RAM >= 18 GB).
Leave the queue for the orchestrator to run. Deliver runs/orchestra/r6/answer-L-sweepbuild.md (<= 400 words).
