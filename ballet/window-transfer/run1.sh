#!/bin/bash
# usage: run1.sh SIZE L S   -- 8-round Ballet-SIZE, total<=k (128:36, 256:37), no window clauses,
# constraint sum W_S..W_{S+L-1} <= B_L-1. UNSAT+DRAT => window lemma holds inside the 8-round instance.
set -u; SIZE=$1; L=$2; S=$3
D=$HOME/exp_runs/ballet-window-transfer-20261201; cd $D/runs
PY=$HOME/explore/aradi/claasp_src/venv/bin/python
KIS=$HOME/kissat/build/kissat; DT=/home/otoi/explore/aradi/shifted/tools/drat-trim
if [ $SIZE = 128 ]; then SD=$HOME/exp_runs/ballet-r8-128-20261123/scripts; K=36; else SD=$HOME/exp_runs/ballet-r8-256-20261127/scripts; K=37; fi
n=b${SIZE}_L${L}_s${S}
$PY -I -c "import sys; sys.path.insert(0,\"$SD\"); import cnfgen; B={3:2,4:6,5:10,6:19,7:26}; cnfgen.build(8,$K,False,[[list(range($S,$S+$L)),0,B[$L]-1]],\"$n.cnf\",header=\"$n window-transfer\")" > $n.gen 2>&1 || { echo "$n GENFAIL"; exit 1; }
t0=$(date +%s.%N); ( ulimit -v 4000000; timeout 21600 $KIS -q $n.cnf $n.drat > $n.kout 2>&1 ); rc=$?; t1=$(date +%s.%N)
ks=$(echo "$t1-$t0"|bc); pb=$(stat -c %s $n.drat)
if [ $rc != 20 ]; then echo -e "$(date -Is)\t$n\tKISSAT_RC$rc\tkissat_s=$ks" >> ../results.tsv; exit 0; fi
while :; do for i in 0 1 2 3; do exec 9>../dslot$i.lock; flock -n 9 && break 2; done; sleep 20; done   # max 4 drat-trim
t0=$(date +%s.%N); ( ulimit -v 12000000; timeout 21600 $DT $n.cnf $n.drat > $n.drattrim 2>&1 ); t1=$(date +%s.%N); flock -u 9
ds=$(echo "$t1-$t0"|bc); v=$(grep -c "s VERIFIED" $n.drattrim)
st=$([ $v = 1 ] && echo UNSAT_VERIFIED || echo DRAT_FAIL)
echo -e "$(date -Is)\t$n\t$st\tkissat_s=$ks\tdrat_s=$ds\tproof_bytes=$pb\tcnf_sha=$(sha256sum $n.cnf|cut -c1-64)\tproof_sha=$(sha256sum $n.drat|cut -c1-64)" >> ../results.tsv
[ $st = UNSAT_VERIFIED ] && { rm -f $n.drat; gzip -f $n.cnf; }
