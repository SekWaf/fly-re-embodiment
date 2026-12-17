#!/bin/bash
# recipe v5 on practice brains: memory step v2 -> navigation (PFNa weight 10) -> settling -> both checks. usage: dev_chain5.sh BRAIN...
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; export PFNA_W=10
for d in "$@"; do
  [ -f $O/P$d.pt ] || bash runs/brain-audit/card.sh mem2-$d runs/brain-audit/mem2.py runs/brain-audit/fit5/seed$d.pt $O/P$d.pt 900 > $O/mem2_$d.log 2>&1
  [ -f $O/QV$d.pt ] || bash runs/brain-audit/card.sh nav5-$d runs/brain-audit/nav2.py $d $O/P$d.pt $O/QV$d.pt 1200 > $O/nav5_$d.log 2>&1
  [ -f $O/Q$d.pt ] || bash runs/brain-audit/card.sh trim5-$d runs/brain-audit/trim.py $O/QV$d.pt $O/Q$d.pt > $O/trim5_$d.log 2>&1
  NPAT='Q{}.pt' bash runs/brain-audit/card.sh vgate5-$d runs/brain-audit/v_gate.py $d 2>&1 | grep -E "^3[1-4] (PASS|FAIL)|Error" | cut -c1-900; cp $O/v_gate_Q.json $O/v_gate_Q$d.json
done
bash runs/brain-audit/card.sh s2Q runs/brain-audit/s2_score.py $(printf 'Q%s ' "$@") 2>&1 | grep -E "^Q|Error"
echo CHAIN5 DONE
