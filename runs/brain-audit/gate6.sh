#!/bin/bash
# usage: gate6.sh NAME BRAIN  (NAME = file in out/v6 without .pt, ending in the brain number)
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; n=$1; d=$2; O=runs/brain-audit/out; L=$O/v6/gate_$n.log; rm -f $O/s2_Z.json "$O/v_gate_v6_${n%$d}.json"
NPAT="v6/${n%$d}{}.pt" bash runs/brain-audit/card.sh vg-$n runs/brain-audit/v_gate.py $d > $L 2>&1; bash runs/brain-audit/card.sh s2-$n runs/brain-audit/s2_score.py Z$n >> $L 2>&1; ../../../.venv/Scripts/python.exe runs/brain-audit/judge.py $n $d | tee -a $L
