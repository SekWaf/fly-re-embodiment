#!/usr/bin/env bash
set -uo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
exec </dev/null >> runs/lean-trace/queue.log 2>&1
date
for arm in on swapL swapR; do .venv/Scripts/python.exe runs/lean-trace/hold.py "$arm" || { echo "FAIL $arm"; exit 1; }; done
echo "ALL DONE"; date
