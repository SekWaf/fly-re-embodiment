#!/usr/bin/env bash
set -uo pipefail
queue_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd -- "$queue_dir/../.."
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
python=.venv/Scripts/python.exe
exec </dev/null >> "$queue_dir/queue.log" 2>&1
date
"$python" "$queue_dir/walk.py" equivalence || { echo "Equivalence FAIL"; exit 1; }
"$python" "$queue_dir/queue_runner.py" || { echo "Walking FAIL (runner)"; exit 1; }
if "$python" "$queue_dir/score.py"; then echo "Walking PASS"; else echo "Walking FAIL"; fi
echo "QUEUE DONE"; date
