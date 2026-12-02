#!/bin/bash
# Re-run one SPEEDY lemma / region (a) instance with proof, record hashes and times (proof deleted after check).
n=$1; B=$HOME/exp_runs/speedy-alzette-20261120/runs; O=$HOME/exp_runs/speedy-rerecord-20261202
DT=/home/otoi/explore/aradi/shifted/tools/drat-trim; K=$HOME/kissat/build/kissat
cd $O; cp $B/$n.cnf $n.cnf
cs=$(sha256sum $n.cnf | cut -d" " -f1)
/usr/bin/time -f "%U %S %e" -o $n.ktime nice -n 17 $K -q $n.cnf $n.drat > $n.kout 2>&1; rc=$?
ps=$(sha256sum $n.drat | cut -d" " -f1); pb=$(stat -c %s $n.drat)
/usr/bin/time -f "%U %S %e" -o $n.dtime nice -n 17 timeout 14400 $DT $n.cnf $n.drat > $n.drattrim 2>&1
v=$(grep -c "s VERIFIED" $n.drattrim)
printf "%s\tkissat_rc=%s\tkissat_user_sys_wall=%s\tdrat_user_sys_wall=%s\tverified=%s\tproof_bytes=%s\tcnf_sha=%s\tproof_sha=%s\n" $n $rc "$(tr ' ' , < $n.ktime)" "$(tr ' ' , < $n.dtime)" $v $pb $cs $ps >> results.tsv
rm -f $n.drat $n.cnf
