# Helper AF (Sol 6.2 high, workspace-write): build the speed anchor and the walking food test

Read runs/orchestra/r6/common.md and AGENTS.md first. Owner decision D-FLY-10 A (2026-12-10 12:16): anchor the
speed number once to Roadrunner measurements, then rerun the walking food test. Plan: docs/tracks/speed-anchor-walk-PLAN.md
(read fully). Do not change its rules, seeds or numbers; if something cannot be done as written, say so in your report
and in a "## Builder notes" section of the plan.

Limits: avoid src/ edits; if one is unavoidable, it must be an option off by default, with a byte-identical off path
shown on a 0.2 s smoke, and unit tests. You may run 0.2 s smokes and single short checks (free RAM >= 18 GB, one brain
at a time). Do NOT run the registered Stage A/B/C runs; the orchestrator launches them. No git commits.

## Tasks
1. Find how the existing `native_forward_curve` (runs/leg-loop manifests; config key in src/fly_reembodiment) was
   measured (script, seeds, durations) and reuse that method for Stage A: runs/speed-anchor/body_curve.py + its output
   results/body_curve.json. Check that a fixed bilateral drive of 0.43 is accepted by the body path (no clipping you
   did not expect) on a 0.2 s smoke.
2. Stage B: runs/speed-anchor/anchor_hold.py reusing runs/rrn-smell-trace or runs/rrn-rest trial logic (import, do not
   modify), Roadrunner resting_firing 11.8 Hz both cells, no smell, seeds 61045001-61045008, 2 s; results per trial.
3. runs/speed-anchor/anchor.py: computes C_anchor, input check, span_hz, speed_ceiling and the curve exactly per the
   plan, writes results/anchor.json with all inputs and provenance; refuses (exit nonzero, no anchor.json) if Stage A
   S_end < 7 mm/s or the Roadrunner gate fails. Unit-test the formula: with the anchor applied, a constant
   command_hz = C_anchor through WalkingCommandReadout.for_native plus the curve must request the drive whose curve speed
   is 7.0 mm/s (within 1%); command_hz = 2 x C_anchor must give at most S_end.
4. Stage C runner runs/speed-anchor/walk.py: the leg-loop/steer-pilot closed-loop trial (runs/leg-loop/run.py and the
   steer pilot's layouts, plume and no-yaw mechanism) with leg sensing on, Roadrunner resting firing 6 Hz both cells,
   and the anchor read from results/anchor.json; arms active, blind, no_yaw; seeds 24208-24211 (confirm unused); four
   bearings; 8 s. Also log command_hz, forward request, Roadrunner spikes per side, labellum-on-sugar contacts if the
   existing trace has them.
5. runs/speed-anchor/score.py: all gates and pass rules of the plan (steer-pilot yaw/progress, leg-loop leg and odor
   gates adapted to these arms, the Roadrunner gate, DNa02 while walking, walking-speed descriptives) ->
   results/walk/score.json. Synthetic fixtures: pass, same-sign yaw, progress-only-from-speed, failed leg gate, failed
   odor gate, failed Roadrunner gate, missing trial -> INVALID.
6. runs/speed-anchor/queue.sh: Stage A, Stage B, anchor.py, then Stage C (48 trials, at most 3 brains in parallel,
   >= 120 s between starts, free RAM >= 18 GB at each start, resumable, clean-directory check), then the scorer. Stop
   cleanly if anchor.py refuses.
7. One 0.2 s Stage C smoke per arm (with a placeholder anchor file marked SMOKE in a separate smoke dir) to check the
   settings load and the trace fields exist; report wall time per simulated second.
8. Append "## Builder notes" (how the old curve was measured, choices, deviations, smoke results) and "## SHA-256 pins"
   (plan bytes before that heading and every new script) to the plan.

Report as FINAL message (<= 600 words) and to runs/orchestra/r6/answer-AF-anchorbuild.md.
