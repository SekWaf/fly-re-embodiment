You are an independent reviewer. You did not do this work. Read-only. Repo root = current directory.
Read docs/tracks/smell-wind-trace-PLAN.md in full, then check it against code and data:
- runs/brain-audit/mb_test.py, gp_test.py, tw_on.py (execed by both), sw_trace.py, sw_read.py, sw_phase.py, sw_pfl3.py, sw_goal_parts.py, sw_dn.py, mb_stats.py, mb_numbers.py
- runs/brain-audit/out/mb_test.json, gp_test.json, mb_numbers.json, sw_read_Q.txt, sw_read_l.txt, sw_phase.txt, sw_pfl3.txt, sw_goal_parts.txt, sw_dn.txt
- docs/tracks/left-out-connections-PLAN.md (result A) for the Siliciano claim.
Rules for tests: one factor at a time, controls both ways, mirrored, inputs shown to arrive, plan first, >= 4 pairs, limits stated, observations labelled.
Answer, in under 700 words: (1) recompute the two headline tables; are they right? (2) are the holds really applied, only to the intended cells, in both clean and vinegar? (3) is any sentence under "What this trace says" or in the observations stronger than the evidence, especially the sign convention (negative = toward the wind), "only through PFL3" and the descending-cell claim? (4) any bug that could hide a real smell-caused turn, for example in how the state is copied, held or scored? Give file:line. End with PASS, PASS WITH CORRECTIONS (list, most important first) or FAIL.
