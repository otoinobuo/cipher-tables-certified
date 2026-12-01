#!/bin/bash
# Queue runner for ballet-ub-20261119. queue.txt: one job per line "<tag> <command...>" (command run with nice 15).
# At most MAXJ of our jobs; a new job starts only if MemAvailable >= 3 GB. Each job gets ulimit -v 3 GB.
# Running jobs: running/<tag>.pid. Stop: kill $(cat sched.pid); kill $(cat running/*.pid)  (PIDs only, never pkill -f)
RUN=$HOME/exp_runs/ballet-ub-20261119; MAXJ=${MAXJ:-8}
cd $RUN; mkdir -p logs running
echo $$ > sched.pid
while true; do
  for p in running/*.pid; do [ -e "$p" ] || continue; kill -0 $(cat $p) 2>/dev/null || { echo "$(date +%FT%T) done $(basename $p .pid)" >> sched.log; rm -f $p; }; done
  nrun=$(ls running/*.pid 2>/dev/null | wc -l)
  line=$(grep -v "^#" queue.txt | grep -v "^$" | head -1)
  if [ -z "$line" ] && [ $nrun -eq 0 ] && [ ! -e keepalive ]; then echo "$(date +%FT%T) queue empty, exit" >> sched.log; rm -f sched.pid; exit 0; fi
  mem=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
  if [ -n "$line" ] && [ $nrun -lt $MAXJ ] && [ $mem -ge 3145728 ]; then
    tag=${line%% *}; cmd=${line#* }
    ( ulimit -v 3145728; exec nice -n 15 bash -c "$cmd" ) > logs/$tag.log 2>&1 &
    echo $! > running/$tag.pid
    echo "$(date +%FT%T) start pid $! $tag (mem ${mem}kB, running before=$nrun)" >> sched.log
    grep -vxF "$line" queue.txt > queue.tmp; mv queue.tmp queue.txt; echo "$line" >> queue.done
    sleep 2; continue
  fi
  sleep 20
done
