You did not design or run this work. Independent check, read-only, do not edit files, no graphics-card runs. Be adversarial and brief (under 700 words).

Repository root: C:\My Projects (AW)\fly-re-embodiment\.claude\worktrees\astra63
Rules to check against: section "Unbiased tests" in C:\My Projects (AW)\fly-re-embodiment\AGENTS.md
Read: docs/tracks/quiet-relays-PLAN.md (plan, then result), docs/tracks/turn-starter-PLAN.md (last section "Result of the rerun"), runs/brain-audit/qr_test.py, tw_on.py, with_ring.py, common.py, qr_read.py, qr_share.py, qr_stats.py, data runs/brain-audit/out/qr_push.json, qr_wake.json, tw_on_Q.json, tw_on_lo.json.

Answer each with CORRECT / OVERSTATED / WRONG / UNDECIDED plus the reason and file:line:
1. The numbers in the result tables match the json files (recompute).
2. The arms really differ in one factor, the changed numbers really reach the model, the forced cells really are forced, and the same state is the starting point for every arm. Look for bugs such as shared state between copies.
3. "The silence of SMP108 is not a sufficient cause of the missing turn."
4. "Quietness of never-recorded central cells is not supported as the cause of the missing UpWiN or vinegar turn."
5. The clean-wind observation under gain x1.5, including its caveats and "probably not through the goal circuit".
6. The claim that 388 contacts = 1.5% of SMP108 inputs makes the weak answer arithmetic, and whether dividing every cell's input by its total contact count is itself a questionable modelling choice, with the Liu 2022 and Fisek 2014 evidence in lit/quiet/answer.md.
Then: the single most informative next step toward "smell makes the fly turn upwind" that uses only real mechanisms or published measurements, and what result would count against it.
