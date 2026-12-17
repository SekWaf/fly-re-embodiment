#!/bin/bash
# recipe v3 on development brains 31-34 (memory cells -> navigation centre v3 -> settling), then the v2 gate on each. Card jobs one at a time.
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out
for d in 31 32 33 34; do
  [ -f $O/M$d.pt ] || bash runs/brain-audit/card.sh mem$d runs/brain-audit/mem_fit.py runs/brain-audit/fit5/seed$d.pt $O/M$d.pt 900 > $O/mem$d.log 2>&1
  [ -f $O/V$d.pt ] || bash runs/brain-audit/card.sh nav3-$d runs/brain-audit/nav2.py $d $O/M$d.pt $O/V$d.pt 1200 > $O/nav2_$d.log 2>&1
  [ -f $O/W$d.pt ] || bash runs/brain-audit/card.sh trim$d runs/brain-audit/trim.py $O/V$d.pt $O/W$d.pt > $O/trim$d.log 2>&1
  echo "$d mem: $(tail -1 $O/mem$d.log | cut -c1-50) | nav: $(grep '^best' $O/nav2_$d.log | cut -c1-160) | trim: $(tail -1 $O/trim$d.log | cut -c1-120)"
done
for d in 31 32 33 34; do NPAT='W{}.pt' bash runs/brain-audit/card.sh vgate$d runs/brain-audit/v_gate.py $d 2>&1 | grep -E "^3[1-4] (PASS|FAIL)" | cut -c1-900; cp $O/v_gate_W.json $O/v_gate_W$d.json; done
echo DEV CHAIN DONE
