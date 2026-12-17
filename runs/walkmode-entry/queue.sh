#!/usr/bin/env bash
# docs/tracks/walkmode-entry-PLAN.md: two workers, staggered start, then the frozen scorer.
cd "/c/My Projects (AW)/fly-re-embodiment"
.venv/Scripts/python.exe scripts/walkmode_entry_run.py --worker 1 --output runs/walkmode-entry/w1 > runs/walkmode-entry/w1.log 2>&1 &
p1=$!
sleep 120
.venv/Scripts/python.exe scripts/walkmode_entry_run.py --worker 2 --output runs/walkmode-entry/w2 > runs/walkmode-entry/w2.log 2>&1 &
p2=$!
wait $p1; e1=$?; wait $p2; e2=$?
echo "workers exit $e1 $e2"
.venv/Scripts/python.exe scripts/walkmode_entry_score.py > runs/walkmode-entry/score.log 2>&1; echo "score exit $?"
