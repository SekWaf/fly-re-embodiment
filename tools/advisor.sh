#!/usr/bin/env bash
# Owner 2026-12-07: advisor = Fable 5.2 high through Claude Code, billed to the owner's API key (the one pi holds).
# Usage (from the project folder, in the background): bash tools/advisor.sh brief.md answer.md [budget_usd]
# Read-only: Read/Grep/Glob/WebSearch/WebFetch only. The key is passed to this one process only, never printed or saved.
set -euo pipefail
brief=$1; answer=$2; budget=${3:-10}
cc=$(ls -d ~/AppData/Roaming/Claude/claude-code/*/*/claude.exe | sort -V | tail -1)
cfg="$HOME/.cache/fly-reembodiment/advisor-claude-config"
mkdir -p "$cfg"
key=$(pi auth print-api-key --provider anthropic 2>/dev/null | tr -d '\r\n')
[[ -n "$key" ]] || { echo "pi has no Anthropic key ready" >&2; exit 2; }
env -u CLAUDECODE -u CLAUDE_CODE_ENTRYPOINT -u CLAUDE_CODE_SSE_PORT \
    CLAUDE_CONFIG_DIR="$cfg" ANTHROPIC_API_KEY="$key" \
    "$cc" -p --no-session-persistence --model claude-fable-5-2 --effort high \
    --permission-mode dontAsk --allowedTools "Read Grep Glob WebSearch WebFetch" \
    --max-budget-usd "$budget" --output-format json < "$brief" > "$answer.json"
python -c "import json,sys;d=json.load(open(sys.argv[1],encoding='utf-8'));open(sys.argv[2],'w',encoding='utf-8').write(d.get('result') or '');print('cost usd',d.get('total_cost_usd'),'models',list((d.get('modelUsage') or {})))" "$answer.json" "$answer"
