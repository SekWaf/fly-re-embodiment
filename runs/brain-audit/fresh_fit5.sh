#!/bin/bash
# fresh brains 41-48: whole-brain repair fit (fit5, frozen) on the card, one at a time, after the development chain. usage: fresh_fit5.sh WAITFILE
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out
until grep -q "DEV CHAIN DONE" "$1" 2>/dev/null; do sleep 60; done
for s in 41 42 43 44 45 46 47 48; do
  until [ -f $O/settled$s.pt ]; do sleep 60; done
  [ -f runs/brain-audit/fit5/seed$s.pt ] || bash runs/brain-audit/card.sh fit5-$s runs/brain-audit/fit5.py $s > $O/fit5_$s.log 2>&1
  echo "$s $(tail -1 $O/fit5_$s.log | cut -c1-120)"
done
echo FRESH FIT5 DONE
