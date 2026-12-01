#!/bin/bash
# Every 30 min while the queue runner is alive: splice closure, CLAASP check of new FOUND files, provenance, table.
RUN=$HOME/exp_runs/ballet-ub-20261119; PY=$HOME/explore/aradi/claasp_src/venv/bin/python
cd $RUN; echo $$ > combine_loop.pid
while true; do
  nice -n 15 $PY -I scripts/combine.py 20 > analysis/combine_latest.txt 2>&1
  for f in results/FOUND_*.json; do
    grep -q '"claasp_weight_equals"' $f || nice -n 15 $PY -I scripts/claasp_verify.py $f >> logs/claasp_verify.log 2>&1
  done
  nice -n 15 $PY -I scripts/provenance.py > /dev/null 2>&1
  echo "$(date +%FT%T) combine pass" >> logs/combine_loop.log
  [ -e sched.pid ] && kill -0 $(cat sched.pid) 2>/dev/null || { echo "$(date +%FT%T) sched gone, last pass done, exit" >> logs/combine_loop.log; rm -f combine_loop.pid; exit 0; }
  sleep 1800
done
