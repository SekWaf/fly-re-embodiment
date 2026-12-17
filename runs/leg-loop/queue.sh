#!/usr/bin/env bash
set -euo pipefail

queue_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd -- "$queue_dir/../.."
export PYTHONPATH=src
export PYTHONDONTWRITEBYTECODE=1
python=.venv/Scripts/python.exe

case "${1:-}" in
    --check)
        [[ $# -eq 1 ]] || exit 2
        exec "$python" "$queue_dir/check.py"
        ;;
    "")
        [[ $# -eq 0 && ${FLY_BRAIN_SLOTS:-1} != 0 ]] || {
            echo 'The queue requires shared brain slots.' >&2
            exit 2
        }
        ;;
    *)
        echo 'Usage: bash queue.sh [--check]' >&2
        exit 2
        ;;
esac

out="$queue_dir/results"
mkdir -- "$out"
exec > >(tee -- "$out/queue.log") 2>&1
"$python" "$queue_dir/check.py"
job_list=$("$python" "$queue_dir/run.py" list | tr -d '\r')
mapfile -t jobs <<< "$job_list"
[[ ${#jobs[@]} -eq 48 ]]

worker() {
    local index=$1 arm seed bearing name failed=0
    while (( index < ${#jobs[@]} )); do
        read -r arm seed bearing <<< "${jobs[index]}"
        name="$arm-$seed-$bearing"
        echo "$(date -Iseconds) requesting $name"
        if "$python" "$queue_dir/run.py" run "$arm" "$seed" "$bearing" --output "$out/$name" >"$out/$name.log" 2>&1; then
            echo "$(date -Iseconds) finished $name"
        else
            echo "$(date -Iseconds) failed $name"
            failed=1
        fi
        index=$((index + 3))
    done
    return "$failed"
}

# run.py serializes brain slot starts across the three shards, 120 s apart.
pids=()
for index in 0 1 2; do
    worker "$index" &
    pids+=("$!")
done
status=0
for pid in "${pids[@]}"; do
    wait "$pid" || status=2
done
score_status=0
"$python" "$queue_dir/score.py" "$out" --output "$out/score.json" || score_status=$?
echo "$(date -Iseconds) all-done (score exit $score_status, worker exit $status)"
if (( status != 0 )); then exit "$status"; fi
exit "$score_status"
