#!/usr/bin/env bash
set -euo pipefail

queue_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd -- "$queue_dir/../.."
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
python=.venv/Scripts/python.exe

lock="$queue_dir/.queue-lock"
if ! mkdir -- "$lock"; then
    printf '%s\n' 'Queue FAIL (another launch holds the lock)' >> "$queue_dir/queue.log"
    exit 1
fi
trap 'rmdir -- "$lock"' EXIT
exec </dev/null >> "$queue_dir/queue.log" 2>&1

if ! "$python" "$queue_dir/walk.py" equivalence; then
    printf '%s\n' 'Equivalence FAIL'
    exit 1
fi
if ! "$python" "$queue_dir/stage1.py" off || ! "$python" "$queue_dir/stage1.py" on; then
    printf '%s\n' 'Stage 1 FAIL (runner)'
    exit 1
fi
"$python" "$queue_dir/score1.py"

if ! "$python" "$queue_dir/queue_runner.py"; then
    printf '%s\n' 'Stage 2 FAIL (runner)'
    exit 1
fi
if "$python" "$queue_dir/score.py"; then
    printf '%s\n' 'Stage 2 PASS'
else
    printf '%s\n' 'Stage 2 FAIL'
    exit 1
fi
