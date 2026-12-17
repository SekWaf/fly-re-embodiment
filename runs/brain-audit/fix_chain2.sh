#!/bin/bash
# the turn replay on the graphics card, after the card lane of fix_chain.sh is done (one job of ours at a time). Resumable.
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; L=$O/v6; B=runs/brain-audit; C="bash $B/card.sh"; W=$B/with_ring.py
until [ -f $O/lz_turn.json ] || grep -q Error $O/lz_turn.log 2>/dev/null; do sleep 20; done
grep -q "Q34 wind cells" $O/tw_on_Q.log 2>/dev/null || $C tw-on-Q $W $B/tw_on.py tw_on_Q $O/Q3{1,2,3,4}.pt > $O/tw_on_Q.log 2>&1
grep -q "lo_34 wind cells" $O/tw_on_lo.log 2>/dev/null || $C tw-on-lo $W $B/tw_on.py tw_on_lo $L/lo_3{1,2,3,4}.pt > $O/tw_on_lo.log 2>&1
grep -hE "Error" $O/tw_on_Q.log $O/tw_on_lo.log | cut -c1-300; echo REPLAY DONE
