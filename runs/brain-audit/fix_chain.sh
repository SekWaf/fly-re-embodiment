#!/bin/bash
# after the independent check (2026-12-16): turn from the first moment, memory with all 8 headings, correct shuffled control. Resumable.
# usage: fix_chain.sh cpu | card     cpu = turn replay on the processor at low priority (frozen brains first); card = memory, settling, turn when the graphics card is free
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; L=$O/v6; B=runs/brain-audit; C="bash $B/card.sh"; W=$B/with_ring.py
if [ "$1" = cpu ]; then
  export BRAIN_DEVICE=cpu OMP_NUM_THREADS=4; P="nice -n 10 ../../../.venv-gpu/Scripts/python.exe -u $W $B/tw_on.py"
  grep -q "Q34 wind cells" $O/tw_on_Q.log 2>/dev/null || $P tw_on_Q $O/Q3{1,2,3,4}.pt > $O/tw_on_Q.log 2>&1
  grep -q "lo_34 wind cells" $O/tw_on_lo.log 2>/dev/null || $P tw_on_lo $L/lo_3{1,2,3,4}.pt > $O/tw_on_lo.log 2>&1
  grep -hE "Error" $O/tw_on_Q.log $O/tw_on_lo.log; echo CPU LANE DONE; exit; fi
grep -q "lo_34.pt rotation" $L/lom8.log 2>/dev/null || $C mem8-lo $W $B/lo_mem.py $L/lo_3{1,2,3,4}.pt > $L/lom8.log 2>&1
export SHUF=1
for d in 31 32 33; do [ -f $L/lz_$d.pt ] || $C lz-trim-$d $W $B/trim.py $L/lsf_$d.pt $L/lz_$d.pt > $L/lzt_$d.log 2>&1; done
grep -q "lz_33.pt rotation" $L/lzm8.log 2>/dev/null || $C mem8-lz $W $B/lo_mem.py $L/lz_3{1,2,3}.pt > $L/lzm8.log 2>&1
[ -f $O/lz_turn.json ] || $C turn-lz $W $B/lo_turn.py lz_turn $L/lz_3{1,2,3}.pt > $O/lz_turn.log 2>&1
grep -hE "rotation|SCRAMBLED|Error" $L/lom8.log $L/lzm8.log | cut -c1-330; grep -hE "^lz|Error" $O/lz_turn.log; echo CARD LANE DONE
