#!/bin/bash
# both recording checks + burst check on repaired brains Q. No turn is measured here except the DNa02 recordings already used in fit5. usage: check6.sh BRAIN...
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out
for d in "$@"; do NPAT='Q{}.pt' bash runs/brain-audit/card.sh vgate-$d runs/brain-audit/v_gate.py $d 2>&1 | grep -E "^[34][0-9] (PASS|FAIL)|Error" | cut -c1-900; cp $O/v_gate_Q.json $O/v6/v_gate_Q$d.json; done
bash runs/brain-audit/card.sh s2Q runs/brain-audit/s2_score.py $(printf 'Q%s ' "$@") 2>&1 | grep -E "^Q|Error"
A=""; for d in "$@"; do A="$A Q$d=$O/Q$d.pt"; done; bash runs/brain-audit/card.sh burst runs/brain-audit/burst.py $A 2>&1 | grep -E "PASS|FAIL|Error"
