# Helper AK (Sol 6.2 high, workspace-write): build the left-antenna smell-cell mirror and its two-stage test

Read runs/orchestra/r6/common.md, AGENTS.md ("Unbiased tests"), and the plan docs/tracks/mirror-left-orns-PLAN.md
first. The plan is the spec; do not change its arms, seeds, measures or pass rules. If something in it cannot be built
as written, stop and say so in your final message instead of improvising.

Context files:
- src/fly_reembodiment/brain/malecns.py: model(), _counterparts, mirror_missing_cells, mirror_antenna_wind_cells
  (copy pattern incl. "partner that is itself copied maps to its copy"), MIRROR_ID_OFFSET.
- src/fly_reembodiment/foraging.py ~285-320 (brain construction; the `table` there is the original annotations and is
  passed to hunger / ORN depression), ~805-830 (how wind copies are hooked to a sense), RestingFiring.
- src/fly_reembodiment/orn.py OrnSense.attach (selects cells by `ann.side`; uses annotation_loader(dataset), i.e. the
  ORIGINAL table, so copies would get no input unless you fix this).
- scripts/smell_sides_audit.py (vinegar-type ranking, PN classification), runs/speed-anchor/ (walk.py, support.py,
  queue_runner.py, score.py: Stage 2 must reuse these unchanged except the one config key), runs/rrn-smell-trace/run.py
  and runs/speed-anchor/anchor_hold.py (held-still harness patterns with Roadrunner rest), src/fly_reembodiment/slots.py
  (brain slots: max 3 parallel workers, staggered starts; ~16 GB free RAM needed per the project memory).

Build:
1. `mirror_left_orns` in malecns.py + model(..., mirror_left_orns=False) + config key `malecns_mirror_left_orns`
   (default False) in foraging.py, with provenance text citing owner D-FLY-11 A 2026-12-10.
2. Make the extended table (with copies, side L) reach OrnSense, hunger smell gains, ORN depression, resting firing,
   and the per-side spike counters used by the Stage 1 and Stage 2 scripts. Off must be byte-identical to today.
3. Tests in tests/ (pytest): off = identical edges/table; on = equal sided counts per type where nR > nL, copies'
   ids/sides, copies receive left odor drive and 8 Hz rest, edge totals as reported. Run the existing test suite.
4. runs/mirror-left-orns/: stage1.py (held-still, 36 runs), score1.py (plan's A, I_left, I_right, input check,
   DNa02 descriptive; mean +- sample SD, n), stage2 wrapper that runs runs/speed-anchor Stage C code with the key on,
   writing to runs/mirror-left-orns/results/walk, and score2 via runs/speed-anchor/score.py on that folder,
   queue.sh that runs Stage 1, scores it, and runs Stage 2 ONLY if Stage 1 passes (print PASS/FAIL lines to
   queue.log). Background-safe: no windows, below-normal priority, headless.
5. A 0.2 s SMOKE run of one Stage 1 run per arm and one Stage 2 trial, marked SMOKE, outside results/.
6. Do NOT launch the real queue. Commit nothing.

Final message: what you built (files), test results, smoke timings (wall s per simulated s), the mirror report
(per type nL before/after, synapses added, kept same side), any deviation from the plan (labelled), and the exact
command to launch the queue.

## Update 16:20 (orchestrator): your blocker is resolved by the plan amendment at the end of
docs/tracks/mirror-left-orns-PLAN.md (copy the speed-anchor runner/scorer into runs/mirror-left-orns/, replace the
source-fingerprint check with the anchor.json hash + a 1.0 s mirror-off equivalence gate against the saved trace).
Build it all now as specified; put the equivalence gate first in queue.sh (stop the queue if it fails).
