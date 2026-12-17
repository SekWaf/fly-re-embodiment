#!/bin/bash
# The two comparison versions of one brain, made after recipe6.sh. usage: controls6.sh BRAIN
# U = unrepaired: everything of the recipe except the navigation fit (settled). S = scrambled: the same navigation fit from the same brain, same random start, same number of later rounds and settling, but with the recorded numbers
# attached to the wrong conditions (nav2.py SCRAMBLE=1: smell and clean exchanged, wind sides and steering sides exchanged). S is never judged, restarted or chosen by the check.
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; L=$O/v6; d=$1; C="bash runs/brain-audit/card.sh"; B=runs/brain-audit; need() { [ -f "$1" ] || { echo "$d stopped: $1 missing"; exit 1; }; }
need $O/Q$d.pt
[ -f $O/U$d.pt ] || $C unrep-$d $B/trim.py $L/c$d.pt $O/U$d.pt > $L/unrep_$d.log 2>&1; need $O/U$d.pt
t=$(for t in 0 1 2; do cmp -s $L/r${t}_$d.pt $L/q1_$d.pt && echo $t; done | head -1); r=$(for k in 1 2 3 4; do cmp -s $L/q${k}_$d.pt $O/Q$d.pt && echo $k; done | head -1); [ -n "$t" ] && [ -n "$r" ] || { echo "$d stopped: kept start or round unknown"; exit 1; }
[ -f $L/x1_$d.pt ] || SCRAMBLE=1 NAV_TRY=$t $C scr1-$d $B/nav2.py $d $L/c$d.pt $L/x1_$d.pt 1200 > $L/scr1_$d.log 2>&1; need $L/x1_$d.pt
[ -f $L/y1_$d.pt ] || $C scrt1-$d $B/trim.py $L/x1_$d.pt $L/y1_$d.pt > $L/scrt1_$d.log 2>&1; need $L/y1_$d.pt
for k in $(seq 2 $r); do
  [ -f $L/x${k}_$d.pt ] || SCRAMBLE=1 NAV_LR=.01 $C scr$k-$d $B/nav2.py $d $L/y$((k-1))_$d.pt $L/x${k}_$d.pt 400 > $L/scr${k}_$d.log 2>&1; need $L/x${k}_$d.pt
  [ -f $L/y${k}_$d.pt ] || $C scrt$k-$d $B/trim.py $L/x${k}_$d.pt $L/y${k}_$d.pt > $L/scrt${k}_$d.log 2>&1; need $L/y${k}_$d.pt
done
cp $L/y${r}_$d.pt $O/S$d.pt; echo "$d controls made: start $t, rounds $r, scrambled fit loss $(grep '^best' $L/scr${r}_$d.log | awk '{print $2}')"
