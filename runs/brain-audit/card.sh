#!/bin/bash
# card.sh LABEL script args...  : run a held-still test on the graphics card, through the heat guard and the 50% governor
M="C:/My Projects (AW)/fly-re-embodiment"; cd "$M/.claude/worktrees/astra63" || exit 1; export BRAIN_DEVICE=cuda OMP_NUM_THREADS=2
L=$1; shift; "$M/.venv/Scripts/python.exe" -u "$M/runs/rate-fit/cool/guard.py" "$L" "$M/.venv-gpu/Scripts/python.exe" -u "$@"
