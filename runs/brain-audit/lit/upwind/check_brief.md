You are an independent checker. You did not design or run this work. Read-only: run no brain simulations, change nothing. Working folder is the repository root of a worktree.

Read: the section "Unbiased tests" in AGENTS.md (if absent here, ../../../AGENTS.md); docs/tracks/left-out-connections-PLAN.md; docs/tracks/turn-starter-PLAN.md; scripts runs/brain-audit/{sil_goal,repair,with_ring,nav3,lo_turn,lo_mem,tw_push,tw_side,tw_out}.py; outputs in runs/brain-audit/out/ (lo_turn.json, lo_turn.log, lo_mem*.log, sil_goal*.log, lo_chain.log, tw_push.json, tw_push.log, tw_side.log, tw_out.log, v6/gate_lo_3?.log, v6/l?m_3?.log).

Claims that will go to the owner:
A. Real FC2 goal cells during smell do not jump to the wind direction (6 flies; a fixed upwind goal excluded; the strict pre-set rule was undecided).
B. In 4/4 practice brains hDeltaK pointed opposite to PFG because PFG was missing when strengths were fitted.
C. Putting the missing connections back and refitting aligned them, but gave no memory beyond a shuffled control, 1/4 passed the full recording check, and the smell-caused turn stayed near 1.5 deg/s (needs 8).
D. Switching on UpWiNs, which turns real hungry flies toward wind, gives no turn in 8/8 model brains; vinegar barely activates them.
E. Observation only: the side of wind from 135 deg hardly spreads into the model brain.

For each: recompute the numbers from the saved outputs, check the code does what the plan says (signs, sides, baseline subtraction, whether clamped cells really drive their targets, whether splitting into pieces changes anything), and say CORRECT / OVERSTATED / WRONG with the evidence. List any defect that could turn a real turn into a false zero. Then say which single next step best separates "wind side does not reach the steering cells" from "smell does not gate it". Under 700 words, most serious first, plain language.
