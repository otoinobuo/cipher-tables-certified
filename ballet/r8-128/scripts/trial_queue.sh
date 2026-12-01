#!/bin/bash
# trial_queue.sh QUEUEFILE MAXJ : runs lines "CNF TIMEOUT [proof]" with at most MAXJ at once. pid in logs/trial_queue.pid
# stop: touch logs/STOP (no new jobs), then kill running kissat by PID (see STATE.md)
D=~/exp_runs/ballet-r8-128-20261123; cd "$D"; Q=$1; M=${2:-2}
echo $$ > logs/trial_queue.pid
while read -r cnf t pr; do
  [ -z "$cnf" ] && continue
  while [ "$(ls runs/*.pid 2>/dev/null | wc -l)" -ge "$M" ]; do sleep 20; done
  [ -f logs/STOP ] && break
  avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
  while [ "$avail" -lt 12 ]; do sleep 60; avail=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo); done
  echo "$(date +%FT%T) start $cnf $t $pr" >> logs/trial_queue.log
  setsid bash scripts/run_cube.sh "$cnf" "$t" $pr < /dev/null > /dev/null 2>&1 &
  sleep 5
done < "$Q"
wait
echo "$(date +%FT%T) queue done" >> logs/trial_queue.log
rm -f logs/trial_queue.pid
