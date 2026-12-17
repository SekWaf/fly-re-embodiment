#!/bin/bash
# v2 fits, seeds 10-14 (docs/tracks/rate-fit-v2-PLAN.md)
cd "/c/My Projects (AW)/fly-re-embodiment"
for s in 10 11 12 13 14; do
  echo "seed $s start $(date +%H:%M)" >> runs/rate-fit/queue2.log
  .venv-gpu/Scripts/python.exe runs/rate-fit/fit2.py $s 400 1.0 > runs/rate-fit/results_v2/seed$s.log 2>&1 || echo "seed $s FAIL" >> runs/rate-fit/queue2.log
  tail -1 runs/rate-fit/results_v2/seed$s.log >> runs/rate-fit/queue2.log
done
echo "ALL DONE $(date +%H:%M)" >> runs/rate-fit/queue2.log
