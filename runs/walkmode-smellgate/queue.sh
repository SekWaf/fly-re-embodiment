#!/usr/bin/env bash
# docs/tracks/walkmode-smellgate-PLAN.md: two workers, staggered start, then the frozen scorer.
cd "/c/My Projects (AW)/fly-re-embodiment"
.venv/Scripts/python.exe scripts/walkmode_smellgate_run.py --worker 1 --output runs/walkmode-smellgate/w1 > runs/walkmode-smellgate/w1.log 2>&1 &
p1=$!
sleep 120
.venv/Scripts/python.exe scripts/walkmode_smellgate_run.py --worker 2 --output runs/walkmode-smellgate/w2 > runs/walkmode-smellgate/w2.log 2>&1 &
p2=$!
wait $p1; e1=$?; wait $p2; e2=$?
echo "workers exit $e1 $e2"
.venv/Scripts/python.exe scripts/walkmode_smellgate_score.py > runs/walkmode-smellgate/score.log 2>&1; echo "score exit $?"
