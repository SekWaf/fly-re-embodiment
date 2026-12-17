#!/bin/bash
# Claude's chain: finish v4, its own held-out check, then Astra's sealed confirmation fits and held-still check. Never walks.
cd "/c/My Projects (AW)/fly-re-embodiment" || exit 1
Q=runs/rate-fit/queue4.log; export OMP_NUM_THREADS=4
until tail -n +1 $Q | grep -q "ALL DONE\|FAILED"; do sleep 60
  if [ -z "$(find runs/rate-fit/results_v4 -mmin -40 -name 'seed3*' | head -1)" ]; then echo "STALLED v4 $(date)"; tail -3 $Q; exit 2; fi; done
grep -q "ALL DONE" $Q || { echo "v4 FAILED"; tail -5 $Q; exit 1; }
for v in v4 v3; do echo "== check $v"; .venv-gpu/Scripts/python.exe runs/rate-fit/check4.py $v 2>&1 | grep -v -i "warn\|sparse_csr"; [ ${PIPESTATUS[0]} = 0 ] || exit 3; done
cd .claude/worktrees/astra63 || exit 1
P=../../../.venv/Scripts/python.exe
for s in fit held; do echo "== confirmation $s $(date)"
  "$P" runs/astra63/round2.py $s --include-r11 --experimental > runs/astra63/confirm_$s.log 2>&1 || { echo "FAILED $s"; tail -20 runs/astra63/confirm_$s.log; exit 4; }
  tail -4 runs/astra63/confirm_$s.log; done
echo "CHAIN DONE $(date)"
