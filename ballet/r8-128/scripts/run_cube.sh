#!/bin/bash
# run_cube.sh CNF TIMEOUT_S [proof]   -> runs kissat at nice 19 under prlimit --as, appends a row to logs/trial.tsv
# memory cap per job: MEMCAP_GB (default 8). Proof (binary DRAT) to runs/<name>.drat if 3rd arg = proof.
set -u
D=~/exp_runs/ballet-r8-128-20261123; cd "$D"
CNF=$1; T=$2; PR=${3:-}; NAME=$(basename "$CNF" .cnf); CAP=${MEMCAP_GB:-8}
OUT=runs/$NAME.out; TV=runs/$NAME.time; P=""
[ "$PR" = proof ] && P=runs/$NAME.drat
echo $$ > runs/$NAME.pid
START=$(date +%FT%T)
prlimit --as=$((CAP*1024*1024*1024)) -- nice -n 19 /usr/bin/time -v -o "$TV" \
  timeout "$T" ~/kissat/build/kissat -q "$CNF" $P > "$OUT" 2>&1
RC=$?
ST=$(grep -m1 '^s ' "$OUT" | awk '{print $2}'); [ -z "$ST" ] && ST="UNKNOWN(rc=$RC)"
UT=$(awk -F': ' '/User time/{print $2}' "$TV"); WT=$(awk -F': ' '/Elapsed .wall/{print $2}' "$TV")
RSS=$(awk -F': ' '/Maximum resident/{print $2}' "$TV")
PSZ=-; [ -n "$P" ] && [ -f "$P" ] && PSZ=$(du -m "$P" | cut -f1)
CHK=-
if [ "$ST" = SATISFIABLE ]; then
  CHK=$(~/explore/aradi/claasp_src/venv/bin/python -I scripts/decode.py "$(dirname "$CNF")/vars.json" "$OUT" | tr '\t' ' ')
  gzip -f "$OUT"
fi
printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$NAME" "$ST" "$UT" "$WT" "$RSS" "$PSZ" "$T" "$START" "$CHK" >> logs/trial.tsv
rm -f runs/$NAME.pid
