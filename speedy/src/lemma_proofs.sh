#!/bin/bash
# For each verified window bound m:p=lb used as a lemma, prove "window <= lb-1 is UNSAT" with DRAT and check by drat-trim.
# usage: lemma_proofs.sh "2:0 2:1 3:0 3:1 4:0"   (sequential, one slot)
BASE=$HOME/exp_runs/speedy-alzette-20261120; cd $BASE
PY=$HOME/explore/aradi/claasp_src/venv/bin/python
DT=/home/otoi/explore/aradi/shifted/tools/drat-trim
ulimit -v 3000000
for key in $1; do
  m=${key%:*}; p=${key#*:}
  lb=$(python3 -I -c "import json;print(json.load(open('runs/sp_win.json'))['$key'])")
  # sub-window lemmas strictly smaller than m
  W=$(python3 -I - <<PY
import json
B=json.load(open('runs/sp_win.json')); m=$m; p=$p; w=[]
for st in range(m):
  for ln in range(2,m):
    if st+ln<=m:
      k=f"{ln}:{(p+st)%2}"
      if k in B: w.append([st,ln,B[k]])
print(json.dumps(w).replace(' ',''))
PY
)
  n=lemma_${m}_${p}
  nice -n 17 $PY -I src/speedy_cnf.py --R 1 --L $m --par $p --K $((lb-1)) --windows "$W" --out runs/$n.cnf > logs/$n.log 2>&1
  T0=$(date +%s)
  nice -n 17 timeout 7200 $HOME/kissat/build/kissat -q runs/$n.cnf runs/$n.drat > runs/$n.out 2>&1; RC=$?
  T1=$(date +%s)
  nice -n 17 timeout 7200 $DT runs/$n.cnf runs/$n.drat > logs/$n.drattrim 2>&1
  V=$(grep -c "s VERIFIED" logs/$n.drattrim)
  echo "$n lb=$lb K=$((lb-1)) kissat_rc=$RC $((T1-T0))s drat_verified=$V windows=$W" >> logs/lemmas.tsv
  rm -f runs/$n.drat
done
