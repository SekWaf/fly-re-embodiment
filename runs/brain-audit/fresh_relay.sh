#!/bin/bash
# fresh brains for steps 4-5: smell relay alone, then settled in the antennal lobe (processor, 2 threads each). usage: fresh_relay.sh SEED...
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; PY=../../../.venv/Scripts/python.exe; export OMP_NUM_THREADS=2
for s in "$@"; do
  [ -f $O/relay$s.pt ] || $PY runs/brain-audit/relay_fit.py $s > $O/relay$s.log 2>&1
  [ -f $O/settled$s.pt ] || $PY runs/brain-audit/relay_settle.py $s > $O/settled$s.log 2>&1
  echo "$s relay $(grep -c '' $O/relay$s.log) lines, settled: $(tail -1 $O/settled$s.log | cut -c1-80)"
done
