#!/bin/bash
# Resume after the 2026-12-14 20:10 pause. Every job skips files that already exist. Start hidden, from the worktree root: bash runs/brain-audit/resume_plan.sh
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out
(bash runs/brain-audit/dev_chain3.sh > $O/dev_chain3.log 2>&1 &)                        # brain 34 (navigation, settling), then the gate on 31-34
(bash runs/brain-audit/fresh_fit5.sh $O/dev_chain3.log > $O/fresh_fit5.log 2>&1 &)       # fresh brains on the card, after the gate
(bash runs/brain-audit/fresh_relay.sh 41 43 45 47 >> $O/fresh_a.log 2>&1 &)              # 45 settles again from its saved relay
(bash runs/brain-audit/fresh_relay.sh 42 44 46 48 >> $O/fresh_b.log 2>&1 &)
(OMP_NUM_THREADS=1 ../../../.venv/Scripts/python.exe runs/brain-audit/s1_realfly.py behind 48 > $O/s1b_behind.log 2>&1 &)
echo resumed
