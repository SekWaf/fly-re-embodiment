#!/bin/bash
# quiet-relays-PLAN.md steps 1 and 2, one after the other on the card, through the heat guard
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; Q="$O/Q31.pt $O/Q32.pt $O/Q33.pt $O/Q34.pt"
for k in push wake; do
  grep -q "QR DONE" $O/qr_$k.log 2>/dev/null || bash runs/brain-audit/card.sh qr-$k runs/brain-audit/with_ring.py runs/brain-audit/qr_test.py qr_$k $k $Q > $O/qr_$k.log 2>&1
  tail -1 $O/qr_$k.log
done
echo QR CHAIN DONE
