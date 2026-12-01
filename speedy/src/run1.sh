#!/bin/bash
# usage: run1.sh NAME TIMEOUT_SEC PROOF(0/1) GEN_SCRIPT [gen args...]
# generates CNF into runs/NAME.cnf, runs kissat with nice 17 / ulimit -v 3GB / timeout, verifies SAT models.
set -u
BASE=$HOME/exp_runs/speedy-alzette-20261120
NAME=$1; TO=$2; PROOF=$3; GEN=$4; shift 4
cd $BASE
PY="$HOME/explore/aradi/claasp_src/venv/bin/python"
[ -x "$PY" ] || PY=python3
ulimit -v 3000000
CNF=runs/$NAME.cnf
echo "$(date -Is) start $NAME gen=$GEN $*" >> logs/$NAME.log
nice -n 17 $PY -I src/$GEN "$@" --out $CNF >> logs/$NAME.log 2>&1 || { echo "GENFAIL" >> logs/$NAME.log; exit 1; }
T0=$(date +%s.%N)
if [ "$PROOF" = 1 ]; then
  nice -n 17 timeout $TO $HOME/kissat/build/kissat -q $CNF runs/$NAME.drat > runs/$NAME.out 2>&1; RC=$?
else
  nice -n 17 timeout $TO $HOME/kissat/build/kissat -q $CNF > runs/$NAME.out 2>&1; RC=$?
fi
T1=$(date +%s.%N)
EL=$(echo "$T1 - $T0" | bc)
case $RC in 10) ST=SAT;; 20) ST=UNSAT;; 124) ST=TIMEOUT_UNKNOWN;; *) ST=RC$RC;; esac
echo "$(date -Is) end $NAME status=$ST elapsed=$EL" >> logs/$NAME.log
echo "$NAME $ST $EL" >> logs/summary.tsv
if [ "$ST" = SAT ]; then nice -n 17 $PY -I src/verify_model.py $CNF runs/$NAME.out >> logs/$NAME.log 2>&1; fi
