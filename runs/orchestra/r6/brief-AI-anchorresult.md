# Helper AI (Astra 6.2 high, read-only): independent result review of the speed anchor + walking food test

Read runs/orchestra/r6/common.md and AGENTS.md ("Unbiased tests") first. You did not design, build or run this test.

Inputs: docs/tracks/speed-anchor-walk-PLAN.md (frozen plan, pre-run deviations, pins), runs/speed-anchor/ (code,
queue.log, results: body curve, anchor hold trials, anchor.json, walk trials and traces, walk/score.json),
.agent/DECISIONS.md D-FLY-10.

Do:
1. Verify pins against bytes on disk; confirm anchor.json was written before any Stage C trial (file times, queue.log)
   and matches the plan's formula from the Stage A/B data (recompute it).
2. Recompute independently (own short script; do not import score.py) from the per-trial traces: every input gate, net
   yaw at 8 s per bearing, block progress contrasts, absolute active progress, walking speed, saturation fractions,
   Roadrunner rates, DNa02 while walking. Report any mismatch with score.json.
3. Write the Result section text for the plan (<= 400 words, plain English, mean +- sample SD and n for every number,
   verdict per the frozen rules, what it can and cannot show, no claim beyond the frozen wording).

Output as FINAL message: verdict line (scores correct / errors found), mismatches, then the Result text under
"## Result (2026-12-10 ...; independent review (helper AI, Astra 6.2 high))". Do not edit files.

Also check and say plainly in the Result (orchestrator noticed these after the run; verify, don't trust):
- Stage A's own new points at drive 0 and 0.025 differ from the original curve points kept below 0.2128. Does that matter for the anchor?
- One Stage B seed (61045003) gave a command rate of 2.0 Hz against 5.4-8.4 for the others (C_anchor 6.30 +- 1.99). Was that seed's Roadrunner inside the gate?
- In Stage C, Roadrunner sat at its resting rate (~5.4-5.8 Hz), not the 11.8 Hz walking rate used for the anchor, so the command cells fired ~1-4 Hz and requested speed stayed well under 7 mm/s. Confirm from traces.
- The left/right antenna odor values are nearly equal (~2% difference) at 12 mm, and right-antenna ORN spikes exceed left by ~50% even with food on the left. Confirm whether the smell input carries a side signal at all (AGENTS.md rule 4).
- Blind arm: all four bearings give identical yaw/speed per seed (expected with no smell?). Confirm.
- Some "ahead" trials have mouth-on-sugar frames in all arms. Report them, and say whether the brain's feeding command was active then.
