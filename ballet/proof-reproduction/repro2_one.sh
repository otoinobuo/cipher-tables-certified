#!/bin/bash
# usage: one.sh RUNDIR NAME : regenerate the proof of a verified instance with kissat and compare its SHA-256 with the record
D=$HOME/exp_runs/$1; n=$2; K=$HOME/kissat/build/kissat; o=$1__$n
rec=$(awk -F"\t" -v n=$n "\$3==n && \$4==\"UNSAT_VERIFIED\"" $D/q/results.tsv | tr "\t" "\n" | grep -E "^(proof_sha|cnf_sha)=" | tr "\n" " ")
zcat $D/qruns/$n.cnf.gz > $o.cnf
cs=$(sha256sum $o.cnf | cut -d" " -f1)
/usr/bin/time -f "%U %e" -o $o.time nice -n 15 $K -q $o.cnf $o.drat > $o.kout 2>&1; rc=$?
ps=$(sha256sum $o.drat | cut -d" " -f1); pb=$(stat -c %s $o.drat)
m=n; echo "$rec" | grep -q "proof_sha=$ps" && echo "$rec" | grep -q "cnf_sha=$cs" && m=y
printf "%s\t%s\tkissat_rc=%s\tuser_wall=%s\tproof_bytes=%s\tcnf_sha=%s\tproof_sha=%s\tmatch=%s\n" $1 $n $rc "$(tr " " , < $o.time)" $pb $cs $ps $m >> repro.tsv
rm -f $o.drat $o.cnf
