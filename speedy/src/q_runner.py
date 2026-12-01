"""Self-running queue (own code). usage: q_runner.py   (run detached; one instance)
- takes q/pending/*.json in name order (prefix = priority), moves to q/running/, starts q_worker.py detached
- at most MAXJ workers (q/MAXJ file, default 4), new start only if MemAvailable >= 3GB and q/PAUSE absent
- each worker gets ulimit -v 3000000 (shell), nice 17
- writes q/runner.pid; stops when q/STOP exists (running workers continue to the end)"""
import os, sys, time, glob, subprocess, shutil
BASE = os.path.expanduser("~/exp_runs/speedy-alzette-20261120")
Q = os.path.join(BASE, "q")
PY = os.path.expanduser("~/explore/aradi/claasp_src/venv/bin/python")
for d in ("pending", "running", "done"):
    os.makedirs(os.path.join(Q, d), exist_ok=True)
open(os.path.join(Q, "runner.pid"), "w").write(str(os.getpid()))
log = open(os.path.join(Q, "runner.log"), "a")


def L(*a):
    print(time.strftime("%F %T"), *a, file=log, flush=True)


def memavail():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"):
            return int(l.split()[1])
    return 0


POP = {}


def alive(pid):
    if pid in POP:
        return POP[pid].poll() is None
    try:
        r = os.waitpid(pid, os.WNOHANG)
        if r[0] == pid:
            return False
    except ChildProcessError:
        pass
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:
        st = open(f"/proc/{pid}/stat").read().split()[2]
        return st != "Z"
    except Exception:
        return False


procs = {}  # jobfile -> pid
# adopt: running files from a previous runner whose worker is gone -> back to pending
for f in glob.glob(os.path.join(Q, "running", "*.json")):
    pf = f + ".pid"
    if os.path.exists(pf) and alive(int(open(pf).read())):
        procs[f] = int(open(pf).read())
    else:
        L("requeue stale", os.path.basename(f))
        shutil.move(f, os.path.join(Q, "pending", os.path.basename(f)))
L("runner start pid", os.getpid())
while not os.path.exists(os.path.join(Q, "STOP")):
    for f, pid in list(procs.items()):
        if not alive(pid):
            POP.pop(pid, None)
            procs.pop(f)
            if os.path.exists(f + ".pid"):
                os.remove(f + ".pid")
            if os.path.exists(f):  # worker died without finishing
                L("worker died, moved to done as CRASH", os.path.basename(f))
                shutil.move(f, os.path.join(Q, "done", os.path.basename(f) + ".crash"))
                with open(os.path.join(Q, "results.tsv"), "a") as rf:
                    rf.write(f"{time.strftime('%F %T')}\t\t{os.path.basename(f)}\tCRASH\n")
    try:
        maxj = int(open(os.path.join(Q, "MAXJ")).read())
    except Exception:
        maxj = 4
    pend = sorted(glob.glob(os.path.join(Q, "pending", "*.json")))
    if pend and len(procs) < maxj and not os.path.exists(os.path.join(Q, "PAUSE")):
        if memavail() >= 3000000:
            f = pend[0]
            dst = os.path.join(Q, "running", os.path.basename(f))
            shutil.move(f, dst)
            p = subprocess.Popen(["bash", "-c", f"ulimit -v 3000000; exec nice -n 17 {PY} -I {BASE}/src/q_worker.py {dst}"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open(os.path.join(Q, "worker.err"), "a"),
                                 start_new_session=True)
            procs[dst] = p.pid
            POP[p.pid] = p
            open(dst + ".pid", "w").write(str(p.pid))
            L("start", os.path.basename(dst), "pid", p.pid, "mem", memavail())
            time.sleep(5)
            continue
        else:
            L("mem low, wait", memavail())
    time.sleep(20)
L("STOP file seen; runner exits (workers keep running)")
