#!/bin/bash
# Claude's chain: train fresh parents 35-38, then the round-three sealed fits and held-still check. Never walks.
cd "/c/My Projects (AW)/fly-re-embodiment" || exit 1; export OMP_NUM_THREADS=4
R=runs/rate-fit/results_v4
for d in 35 36 37 38; do [ -f $R/seed$d.pt ] && continue
  echo "$(date +%H:%M) start $d"; .venv-gpu/Scripts/python.exe -u runs/rate-fit/fit4.py $d >> $R/seed$d.log 2>&1 || { echo "FAILED parent $d"; tail -5 $R/seed$d.log; exit 1; }
  echo "$(date +%H:%M) done $d"; done
cd .claude/worktrees/astra63 || exit 1; P=../../../.venv/Scripts/python.exe; D=runs/astra63
"$P" -u $D/seal3.py fit > $D/preflight3.log 2>&1 || { echo "FAILED preflight"; tail -20 $D/preflight3.log; exit 2; }
for s in fit held; do echo "== $s $(date)"; "$P" -u $D/seal3.py $s --experimental > $D/${s}3.log 2>&1 || { echo "FAILED $s"; tail -25 $D/${s}3.log; exit 3; }; tail -2 $D/${s}3.log; done
echo "CHAIN3 DONE $(date)"
