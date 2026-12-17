# Helper AH (Sol 6.2 high, workspace-write): apply the reviewer's pre-run fixes to the speed anchor + walking test

Read runs/orchestra/r6/common.md first. Do NOT edit src/. No registered runs, no git commits. Smokes <= 0.2 s only
(free RAM >= 18 GB, one brain at a time).

The independent reviewer's verdict is in runs/orchestra/r6/answer-AG-anchorreview.md (fixes 1-5). Apply all five
exactly as written there, no more and no less:
- docs/tracks/speed-anchor-walk-PLAN.md: add "## Pre-run deviations (decided by independent reviewer AG, 2026-12-10)"
  ABOVE "## SHA-256 pins", quoting the reviewer's replacement texts (fixes 3 and 4); strike through (~~ ~~) the replaced
  plan sentences in place and mark "(replaced, see Pre-run deviations)". Note fixes 1, 2 and 5 as implementation fixes
  of the existing plan. Change no other plan text.
- Code in runs/speed-anchor/ (score.py leg gate coincident spikes; load_trial forward-command replay and no_yaw check;
  saturation fraction and Roadrunner per-seed reporting; progress interpretation and meal wording in outputs; canonical
  anchor.json enforcement in walk.py run; nonzero blind exposure -> FAIL/UNREADABLE) with the fixtures the reviewer
  lists. If the forward-replay check needs a field the trace lacks, add it to walk.py's trace (telemetry only) and
  rerun one 0.2 s smoke of each arm with the SMOKE anchor to confirm the check passes on real output.
- Rerun all tests and fixtures; regenerate the SHA-256 pins for every changed file and the plan.

Report (<= 300 words) as FINAL message and to runs/orchestra/r6/answer-AH-anchorfix.md: each fix and where it landed,
test results, smoke results, new pins.
