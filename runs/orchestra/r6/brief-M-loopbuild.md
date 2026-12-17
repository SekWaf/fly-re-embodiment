# Builder (Sol 6.2 high, workspace-write): leg sensing in the walking (closed-loop) fly, off by default
Read runs/orchestra/r6/common.md, runs/orchestra/r6/answer-F-body.md (code locations, proposed insertion),
src/fly_reembodiment/leg_senses.py (frozen encoder; do not change its behaviour), docs/tracks/leg-senses-PLAN.md (Result),
docs/tracks/steer-pilot-PLAN.md (the closed-loop steering test this will reuse) and its scripts/runner under runs/steer-pilot/.
Owner decision D-FLY-7 A allows adding leg sensing as an option; it must stay OFF by default. Exception to common.md:
you may edit src/ to add the option, nothing else; existing behaviour with the option off must be byte-identical (prove it
with a short regression: the same 0.2 s closed-loop smoke with the option absent vs off gives identical traces). No commits.
Do:
1. Add option `leg_mechanosensation` (default False) to the closed loop (make_parts / foraging config as answer-F proposes).
   When True, each 20 ms coupling window reads the simulated legs (named FeTi geometric angle and its rate per leg, front
   tarsus ground contact from completed physics substeps of the previous window, no look-ahead) and feeds the frozen encoder;
   rates merge by max with other senses. Encoder state resets per trial. Log per-window afferent spikes per class per side
   and DNa02/AN03A008/AN04B003 spikes per side into the trial trace.
2. Unit test: live encoder input on a recorded body step equals the replay encoder on the same samples (same function).
3. Prepare (do not launch) a closed-loop runner that reuses the steer-pilot design exactly (4 bearings left/right/ahead/
   behind at 12 mm, same plume construction, 8 s, same audits and scorer) with new development seeds 24204-24207 (check
   runs/ for prior use) and three arms: legs_on_active, legs_on_blind, legs_off_active. Queue script runs/leg-loop/queue.sh
   (at most 3 workers, 2 min stagger, free RAM >= 16 GB each). Extend the steer-pilot scorer only by adding leg-sense
   columns and the arm names; keep its verdict rules.
4. One 0.2 s smoke with the option on (free RAM >= 18 GB; two other brain runs may be active, stay within 4 total).
Deliver runs/orchestra/r6/answer-M-loopbuild.md (<= 500 words): files changed with line refs, regression proof, smoke
numbers (afferent spikes per side, DNa02 per side), anything you could not do.
