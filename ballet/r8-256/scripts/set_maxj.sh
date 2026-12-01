#!/bin/bash
# Fill the 24 threads: MAXJ = max(2, 23 - fuzzers - SPEEDY kissat/drat-trim - other Ballet kissat/drat-trim)
D=$HOME/exp_runs/ballet-r8-256-20261127
fz=$(pgrep -c -f '^./fuzz_' || true)
sp=$(pgrep -a -f '^/home/otoi/(kissat/build/kissat|explore/aradi/shifted/tools/drat-trim) ' | grep -c -E 'speedy-alzette|T4_r5|T[0-9]_r[0-9]' || true)
b128=$(pgrep -a -f '^/home/otoi/(kissat/build/kissat|explore/aradi/shifted/tools/drat-trim) ' | grep -c 'ballet-r8-128' || true)
me=$(pgrep -a -f "^/home/otoi/(kissat/build/kissat|explore/aradi/shifted/tools/drat-trim) " | grep -c "ballet-r8-256" || true)
wk=$(ls $D/q/running 2>/dev/null | grep -c "json$" || true)
wait=$((wk - me)); [ $wait -lt 0 ] && wait=0
n=$((23 - fz - sp - b128)); [ $n -lt 2 ] && n=2
old=$(cat $D/q/BUDGET 2>/dev/null || echo -)
if [ "$old" != "$n" ]; then echo $n > $D/q/BUDGET; echo "$(date '+%F %T') budget $old -> $n (fuzz=$fz speedy=$sp b128=$b128 waiting=$wait)" >> $D/q/runner.log; fi
# 2026-11-29: if memory runs out, the OOM killer should pick a cheap Ballet piece, not a long SPEEDY drat-trim
for p in $(pgrep -f "^/home/otoi/(kissat/build/kissat|explore/aradi/shifted/tools/drat-trim) .*ballet-r8-256"); do echo 900 > /proc/$p/oom_score_adj 2>/dev/null; done
