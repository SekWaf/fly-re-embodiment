#!/bin/bash
# left-out-connections-PLAN.md part B on the practice brains: refit with the contacts in -> settle -> full frozen gate -> memory test -> smell-caused turn; then the shuffled arm (refit, memory, turn). Resumable. usage: lo_chain.sh
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; L=$O/v6; B=runs/brain-audit; C="bash $B/card.sh"; W=$B/with_ring.py
for arm in lo ls; do for d in 31 32 33 34; do
  [ $arm = ls ] && export SHUF=1 || unset SHUF
  [ -f $L/${arm}f_$d.pt ] || $C $arm-fit-$d $B/nav3.py $d $O/Q$d.pt $L/${arm}f_$d.pt 1200 > $L/${arm}f_$d.log 2>&1
  [ -f $L/${arm}f_$d.pt ] || { echo "$arm $d FIT FAILED: $(tail -1 $L/${arm}f_$d.log | cut -c1-300)"; continue; }
  echo "$arm $d fit: $(grep -E '^(best|ring)' $L/${arm}f_$d.log | cut -c1-700)"
  [ -f $L/${arm}_$d.pt ] || $C $arm-trim-$d $W $B/trim.py $L/${arm}f_$d.pt $L/${arm}_$d.pt > $L/${arm}t_$d.log 2>&1
  [ -f $L/${arm}m_$d.log ] || $C $arm-mem-$d $W $B/lo_mem.py $L/${arm}_$d.pt > $L/${arm}m_$d.log 2>&1; grep rotation $L/${arm}m_$d.log
done; done; unset SHUF
for d in 31 32 33 34; do
  n=lo_$d; G=$L/gate_$n.log; if ! grep -qE "^$d (PASS|FAIL)" $G 2>/dev/null; then rm -f $O/s2_Z.json $O/v_gate_v6_lo_.json; NPAT="v6/lo_{}.pt" $C vg-$n $W $B/v_gate.py $d > $G 2>&1; $C s2-$n $W $B/s2_score.py Z$n >> $G 2>&1; ../../../.venv/Scripts/python.exe $B/judge.py $n $d >> $G 2>&1; fi; tail -1 $G | cut -c1-400
done
echo LEFT-OUT CHAIN DONE
