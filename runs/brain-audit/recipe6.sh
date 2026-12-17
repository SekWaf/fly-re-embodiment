#!/bin/bash
# The whole repair after fit5, for one brain (v11; frozen when the practice brains pass): memory cells -> APL headroom -> short whole-brain refit -> as much of it as keeps the brain calm
# -> navigation centre (up to 3 random starts, each settled; stops at the first with loss <= 1.5 that leaves the whole brain calm, <= 100 cells moving before settling; else keeps the best: calm first, then lowest loss) -> up to 3 more rounds of (short navigation fit on the best brain so far = fewest lines missed, settling), stopping at the first round where every recording line holds.
# usage: recipe6.sh BRAIN
cd "C:/My Projects (AW)/fly-re-embodiment/.claude/worktrees/astra63"; O=runs/brain-audit/out; L=$O/v6; mkdir -p $L; d=$1; C="bash runs/brain-audit/card.sh"; B=runs/brain-audit
need() { [ -f "$1" ] || { echo "$d stopped: $1 missing"; exit 1; }; }
loss() { grep "^best" $1 | awk '{print $2}'; }
[ -f $O/P$d.pt ] || $C mem-$d    $B/mem2.py     $B/fit5/seed$d.pt $O/P$d.pt 900 > $O/mem2_$d.log 2>&1; need $O/P$d.pt
[ -f $L/a$d.pt ] || $C apl-$d    $B/apl_room.py $O/P$d.pt $L/a$d.pt 1,10 > $L/apl$d.log 2>&1; need $L/a$d.pt
[ -f $L/p$d.pt ] || $C polish-$d $B/polish.py   $d $L/a$d.pt $L/p$d.pt 50 > $L/polish$d.log 2>&1; need $L/p$d.pt
[ -f $L/c$d.pt ] || $C calm-$d   $B/calm.py     $L/a$d.pt $L/p$d.pt $L/c$d.pt > $L/calm$d.log 2>&1; need $L/c$d.pt
moving() { grep "^0 moving" $1 | awk '{print $3}'; }
if [ ! -f $L/q1_$d.pt ]; then
  for t in 0 1 2; do
    [ -f $L/s${t}_$d.pt ] || NAV_TRY=$t $C nav-$t-$d $B/nav2.py $d $L/c$d.pt $L/s${t}_$d.pt 1200 > $L/start${t}_$d.log 2>&1; need $L/s${t}_$d.pt
    [ -f $L/r${t}_$d.pt ] || $C settle-$t-$d $B/trim.py $L/s${t}_$d.pt $L/r${t}_$d.pt > $L/settle${t}_$d.log 2>&1; need $L/r${t}_$d.pt
    awk -v x="$(loss $L/start${t}_$d.log)" -v m="$(moving $L/settle${t}_$d.log)" 'BEGIN{exit !(x<=1.5 && m<=100)}' && break
  done
  T=$(for t in 0 1 2; do [ -f $L/r${t}_$d.pt ] && echo "$(moving $L/settle${t}_$d.log) $(loss $L/start${t}_$d.log) $t"; done | awk '{print ($1>100?1:0), $2, $1, $3}' | sort -k1,1n -k2,2g); echo "$T" | sed "s/^/$d starts (restless?, loss, cells moving, start): /"; t=$(echo "$T" | head -1 | awk '{print $4}'); cp $L/r${t}_$d.pt $L/q1_$d.pt
fi
best=99; bj=1
for k in 1 2 3 4; do
  [ $k -eq 1 ] || [ -f $L/n${k}_$d.pt ] || NAV_LR=.01 $C nav$k-$d $B/nav2.py $d $L/q${bj}_$d.pt $L/n${k}_$d.pt 400 > $L/nav${k}_$d.log 2>&1
  [ -f $L/q${k}_$d.pt ] || $C trim$k-$d $B/trim.py $L/n${k}_$d.pt $L/q${k}_$d.pt > $L/trim${k}_$d.log 2>&1; need $L/q${k}_$d.pt
  grep -qE "^$d (PASS|FAIL) q" $L/gate_q${k}_$d.log 2>/dev/null || bash $B/gate6.sh q${k}_$d $d > /dev/null; V=$(grep -E "^$d (PASS|FAIL) q" $L/gate_q${k}_$d.log)
  [ -n "$V" ] || { echo "$d stopped: check $k did not run"; exit 1; }
  n=$(echo "$V" | grep -o "'[^']*'" | wc -l); echo "round $k: $V"; if [ $n -lt $best ]; then best=$n; bj=$k; cp $L/q${k}_$d.pt $O/Q$d.pt; fi
  [[ "$V" == "$d PASS"* ]] && break
done
exit 0
