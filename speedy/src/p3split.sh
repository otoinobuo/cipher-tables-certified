#!/bin/bash
# region 3 (x6+x7>=15, total<=33) split by x8 = 1..5, 6+ ; each: kissat with DRAT, then drat-trim (sequential, one slot)
BASE=$HOME/exp_runs/speedy-alzette-20261120; cd $BASE
DT=/home/otoi/explore/aradi/shifted/tools/drat-trim
W=$(python3 -I src/mkwin.py runs/sp_win.json 8)
for x8 in 1 2 3 4 5 6+; do
  n=sp4_p3_x8_${x8/+/p}
  bash src/run1.sh $n 7200 1 speedy_cnf.py --R 4 --K 33 --pairge 3 --windows "$W" --pattern="-,-,-,-,-,-,-,$x8"
  ( ulimit -v 3000000; nice -n 17 timeout 7200 $DT runs/$n.cnf runs/$n.drat > logs/$n.drattrim 2>&1 )
  echo "$n drat_verified=$(grep -c 's VERIFIED' logs/$n.drattrim) proof_bytes=$(stat -c %s runs/$n.drat) $(grep -E 'MEMOUT|TIMEOUT' logs/$n.drattrim | head -1)" >> logs/p3split.tsv
done
