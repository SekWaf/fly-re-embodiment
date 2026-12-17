#!/usr/bin/env bash
set -euo pipefail

queue_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd -- "$queue_dir/../.."
export PYTHONPATH=src
export PYTHONDONTWRITEBYTECODE=1
exec .venv/Scripts/python.exe "$queue_dir/queue_runner.py" "$@"
