#!/usr/bin/env bash
# docs/tracks/leg-senses-PLAN.md: two workers, staggered start, then the frozen scorer.
set -u
cd "$(dirname "$0")/../.." || exit 1
export PYTHONPATH=src
export FLY_BRAIN_MAX_CONCURRENT=2
root=runs/leg-senses
python=.venv/Scripts/python.exe

"$python" -B scripts/leg_senses_run.py --worker 1 --output "$root/w1" > "$root/w1.log" 2>&1 &
p1=$!
sleep 120
"$python" -B scripts/leg_senses_run.py --worker 2 --output "$root/w2" > "$root/w2.log" 2>&1 &
p2=$!
wait "$p1"
e1=$?
wait "$p2"
e2=$?
echo "workers exit $e1 $e2"
"$python" -B scripts/leg_senses_score.py --root "$root" > "$root/score.log" 2>&1
score=$?
echo "score exit $score"
(( e1 == 0 && e2 == 0 && score == 0 ))
