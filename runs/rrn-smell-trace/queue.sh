#!/usr/bin/env bash
# Run from Git Bash. Use --resume to continue an interrupted batch in this directory.
set -uo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." || exit 1

if (( $# > 1 )) || { (( $# == 1 )) && [[ $1 != --resume ]]; }; then
    printf '%s\n' 'Usage: bash runs/rrn-smell-trace/queue.sh [--resume]' >&2
    exit 1
fi

export PYTHONPATH=src
export MPLBACKEND=Agg
python_bin=${RRN_PYTHON:-.venv/Scripts/python.exe}
root=runs/rrn-smell-trace
results=$root/results
marker=$results/.registered-batch
lock=$results/.queue-lock
workers=()

if [[ ! -s $results/anatomy.json ]]; then
    printf '%s\n' 'Frozen results/anatomy.json is required before starting the registered batch.' >&2
    exit 1
fi
if ! mkdir -- "$lock"; then
    printf '%s\n' "The batch lock already exists at $lock." >&2
    exit 1
fi
trap 'rmdir -- "$lock"' EXIT
trap 'for pid in "${workers[@]}"; do kill "$pid" 2>/dev/null || true; done; wait; exit 130' INT TERM

if (( $# == 0 )); then
    for path in "$marker" "$results/cells.json" "$results/stage1" "$results/stage2"; do
        if [[ -e $path ]]; then
            printf '%s\n' "Registered output already exists at $path. Use --resume for this batch." >&2
            exit 1
        fi
    done
    printf '%s\n' 'rrn-smell-trace registered batch' > "$marker" || exit 1
elif [[ ! -f $marker ]]; then
    printf '%s\n' 'No registered batch marker found for --resume.' >&2
    exit 1
fi

wait_worker() {
    wait "${workers[0]}" || worker_failed=1
    workers=("${workers[@]:1}")
}

run_stage() {
    local stage=$1 kind hz worker_failed=0
    shift
    mkdir -p -- "$results/stage$stage/logs" || return 1
    for kind in "$@"; do
        for hz in 0 6; do
            if (( ${#workers[@]} >= 3 )); then
                wait_worker
            fi
            # The shared brain slots gate each actual graph load at 18 GiB free
            # (including Windows commit headroom) and space those starts by 120 s.
            "$python_bin" "$root/run.py" --stage "$stage" --hz "$hz" --silence-type "$kind" \
                >> "$results/stage$stage/logs/$kind-${hz}hz.log" 2>&1 &
            workers+=("$!")
        done
    done
    while (( ${#workers[@]} )); do
        wait_worker
    done
    "$python_bin" "$root/score.py" "stage$stage" || return $?
    return "$worker_failed"
}

run_stage 1 none || exit $?
arm_lines=$("$python_bin" "$root/score.py" stage2 --arms) || exit $?
arm_lines=${arm_lines//$'\r'/}
if [[ -n $arm_lines ]]; then
    mapfile -t arms <<<"$arm_lines"
    run_stage 2 "${arms[@]}"
else
    "$python_bin" "$root/score.py" stage2
fi
