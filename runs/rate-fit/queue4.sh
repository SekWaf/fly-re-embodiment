#!/bin/bash
# v4 fits, one at a time, GPU under half (governor.py). Stop: kill this script and the fit4.py python process.
cd "/c/My Projects (AW)/fly-re-embodiment"; export OMP_NUM_THREADS=4
for s in 30 31 32 33 34; do
  [ -f runs/rate-fit/results_v4/seed$s.pt ] && continue
  echo "$(date +%H:%M) start $s"; .venv-gpu/Scripts/python.exe runs/rate-fit/fit4.py $s >> runs/rate-fit/results_v4/seed$s.log 2>&1 || { echo "seed $s FAILED"; exit 1; }
  echo "$(date +%H:%M) done $s"
done; echo "ALL DONE"
