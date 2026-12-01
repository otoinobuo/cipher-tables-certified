#!/bin/bash
# start the ballet-r8 campaign runner if not running (safe to call repeatedly / at boot)
BASE=$HOME/exp_runs/ballet-r8-128-20261123
cd $BASE || exit 1
[ -f q/STOP ] && exit 0
if [ -f q/runner.pid ] && kill -0 $(cat q/runner.pid) 2>/dev/null && grep -q q_runner /proc/$(cat q/runner.pid)/cmdline 2>/dev/null; then exit 0; fi
setsid nohup nice -n 19 $HOME/explore/aradi/claasp_src/venv/bin/python -I scripts/q_runner.py > q/runner.stdout 2>&1 < /dev/null &
echo "$(date '+%F %T') start_queue: runner launched pid $!" >> q/runner.log
