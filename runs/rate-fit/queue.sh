#!/bin/bash
cd "/c/My Projects (AW)/fly-re-embodiment"
for s in 0 1 2 3 4; do
  echo "seed $s start $(date +%H:%M)"
  .venv-gpu/Scripts/python.exe -W ignore runs/rate-fit/fit.py $s 600 0.001 > runs/rate-fit/results/seed$s.log 2>&1 || echo "seed $s FAIL"
  tail -1 runs/rate-fit/results/seed$s.log
done
echo "ALL DONE $(date +%H:%M)"
