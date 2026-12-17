# Builder (Sol 6.2 high, workspace-write): apply plan-review fixes to the closed-loop leg-sensing pilot
Read runs/orchestra/r6/common.md, docs/tracks/leg-loop-PLAN.md (incl. "Plan review" section), runs/orchestra/r6/
answer-P-loopreview.md (the review, with file:line refs), runs/leg-loop/, scripts/steer_pilot_*.py,
src/fly_reembodiment/leg_feedback.py. Exception to common.md: you may edit those files and add to the plan; keep the
option off by default and do not change src behaviour with it off. No commits. Do not launch the 8 s queue.
Apply Fix 1-3 and both optional items exactly as the review states. For Fix 1, define and write into the plan (section
"Leg input gate", before any scored run) a concrete rule, e.g.: in each legs-on arm, per seed and side, the encoder's
expected input (from the logged body samples, recomputed independently in the scorer) is nonzero for hook, club and touch,
and actual afferent spikes for hook, club and touch on that side exceed the legs-off arm's on that side in >= 3/4 seeds at
each bearing; claw reported only. Zero encoder drive in legs-off. Fixtures: silent, side-swapped, missing. For Fix 3,
produce the matched pre-change trace by running the scored off path at git HEAD~0 vs the pre-change commit 8bdfaba's
source? (use `git stash`-free means: a temporary worktree is fine under runs/tmp) on seed 24204 left layout 0.2 s and
compare original fields. Define "while walking" (e.g. body speed > 1 mm/s over the 20 ms window) and the denominator.
Pin SHA-256 of plan, runner, scorer into the plan. Run the scorer fixtures and the 0.2 s checks (free RAM >= 18 GB).
Deliver runs/orchestra/r6/answer-Q-loopfix.md (<= 400 words).
