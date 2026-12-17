# Helper AG (Astra 6.2 high, read-only): independent pre-run review of the speed anchor and walking food test

Read runs/orchestra/r6/common.md and AGENTS.md ("Unbiased tests") first. You did not design or build this. Review once,
before any registered run.

Inputs: docs/tracks/speed-anchor-walk-PLAN.md (plan, Builder notes, pins), runs/speed-anchor/ (all scripts, fixtures,
smoke output), runs/orchestra/r6/answer-AF-anchorbuild.md, the reused designs docs/tracks/steer-pilot-PLAN.md and
docs/tracks/leg-loop-PLAN.md and their code (runs/leg-loop/), src/fly_reembodiment/motor.py WalkingCommandReadout,
.agent/DECISIONS.md D-FLY-10 (owner's decision and its wording).

Check:
1. The anchor matches the owner's decision: one-time, computed mechanically from the stated measurements, frozen before
   Stage C, no path by which Stage C results could change it. Formula correct (check the readout + curve arithmetic
   yourself). Stage A truncation rule and the S_end < 7 stop are implemented. Nothing is a hidden push into brain cells
   with no real source (11.8 Hz Roadrunner only in Stage B; 6 Hz measured rest in Stage C).
2. The walking test against the nine rules: arms differ by one factor, mirrored/balanced layouts, input gates (leg,
   odor, Roadrunner) checked before behaviour, n and spread, fresh seeds unused before, reserved seeds untouched.
3. Code matches the plan (seeds, durations, arms, thresholds, boundaries, INVALID paths); pins match the bytes.
4. Anything that would make a PASS or FAIL meaningless (e.g. faster walking alone passing progress, speed ceiling
   reached in every trial, the no_yaw control also changing speed).

Output: READY or NEEDS FIXES; for each fix the exact replacement text or code change, labelled "pre-run deviation decided
by the independent reviewer" if it changes the plan. Do not edit files. Under 700 words, as your FINAL message.
