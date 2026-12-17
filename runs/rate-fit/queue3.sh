#!/bin/bash
# v3 fits, seeds 20-24 (docs/tracks/rate-fit-v3-PLAN.md)
cd "/c/My Projects (AW)/fly-re-embodiment"
for s in 20 21 22 23 24; do
  echo "seed $s start $(date +%H:%M)" >> runs/rate-fit/queue3.log
  .venv-gpu/Scripts/python.exe runs/rate-fit/fit3.py $s 600 > runs/rate-fit/results_v3/seed$s.log 2>&1 || echo "seed $s FAIL" >> runs/rate-fit/queue3.log
  tail -1 runs/rate-fit/results_v3/seed$s.log >> runs/rate-fit/queue3.log
done
echo "ALL DONE $(date +%H:%M)" >> runs/rate-fit/queue3.log
