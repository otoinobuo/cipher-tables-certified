#!/usr/bin/env python3
"""Campaign queue runner (own code; mirrors speedy-alzette q_runner). One instance, run detached.
- q/pending/*.json in name order -> q/running/, starts q_worker.py (nice 19, new session)
- concurrency: q/MAXJ if present (manual override), else 2 while SPEEDY T4 kissat pieces exist, 6 after they are gone
- new start only if MemAvailable >= 6 GB, free disk >= 100 GB, and q/PAUSE absent
- q/STOP: runner exits (running workers finish their job)"""
import os, time, glob, subprocess, shutil
BASE = os.path.expanduser("~/exp_runs/ballet-r8-256-20261127")
Q = f"{BASE}/q"; RUNS = f"{BASE}/qruns"
PY = os.path.expanduser("~/explore/aradi/claasp_src/venv/bin/python")
for d in ("pending", "running", "done"): os.makedirs(f"{Q}/{d}", exist_ok=True)
open(f"{Q}/runner.pid", "w").write(str(os.getpid()))
log = open(f"{Q}/runner.log", "a")
def L(*a): print(time.strftime("%F %T"), *a, file=log, flush=True)
def memavail_gb():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1]) / 1048576
    return 0
def disk_free_gb():
    s = os.statvfs(BASE); return s.f_bavail * s.f_frsize / 2**30
def speedy_alive():
    for p in os.listdir("/proc"):
        if not p.isdigit(): continue
        try: c = open(f"/proc/{p}/cmdline", "rb").read()
        except Exception: continue
        if b"speedy-alzette-20261120/qruns/T4_r5_k44" in c and b"kissat" in c: return True
    return False
def alive(pid):
    try:
        r = os.waitpid(pid, os.WNOHANG)
        if r[0] == pid: return False
    except ChildProcessError: pass
    try: os.kill(pid, 0)
    except OSError: return False
    try: return open(f"/proc/{pid}/stat").read().split()[2] != "Z"
    except Exception: return False
def clean_partial(n):
    for ext in (".cnf", ".drat", ".out", ".drattrim"):
        p = f"{RUNS}/{n}{ext}"
        if os.path.exists(p): os.remove(p)
procs = {}
for f in glob.glob(f"{Q}/running/*.json"):
    pf = f + ".pid"
    if os.path.exists(pf) and alive(int(open(pf).read())): procs[f] = int(open(pf).read())
    else:
        n = os.path.basename(f)[:-5]; clean_partial(n)
        for x in (pf, f + ".child", f + ".wkis", f + ".wdrat"):
            if os.path.exists(x): os.remove(x)
        L("requeue stale", n); shutil.move(f, f"{Q}/pending/{n}.json")
L("runner start pid", os.getpid())
last_maxj = None; last_wait = 0
while not os.path.exists(f"{Q}/STOP"):
    for f, pid in list(procs.items()):
        if not alive(pid):
            procs.pop(f)
            for x in (f + ".pid", f + ".child", f + ".wkis", f + ".wdrat"):
                if os.path.exists(x): os.remove(x)
            if os.path.exists(f):
                n = os.path.basename(f)[:-5]
                L("worker died -> CRASH", n); shutil.move(f, f"{Q}/done/{n}.json.crash")
                with open(f"{Q}/results.tsv", "a") as rf: rf.write(f"{time.strftime('%F %T')}\t\t{n}\tCRASH\n")
    try: maxj = int(open(f"{Q}/BUDGET").read()) + 2
    except Exception: maxj = 6
    if glob.glob(f"{Q}/running/*.wdrat") or glob.glob(f"{Q}/running/*.wkis"): maxj = min(maxj, len(procs))
    if maxj != last_maxj: L("maxj", maxj); last_maxj = maxj
    pend = sorted(glob.glob(f"{Q}/pending/*.json"))
    if pend and len(procs) < maxj and not os.path.exists(f"{Q}/PAUSE"):
        m, d = memavail_gb(), disk_free_gb()
        if m >= 6 and d >= 100:
            f = pend[0]; dst = f"{Q}/running/{os.path.basename(f)}"; shutil.move(f, dst)
            p = subprocess.Popen(["nice", "-n", "19", PY, "-I", f"{BASE}/scripts/q_worker.py", dst],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=open(f"{Q}/worker.err", "a"), start_new_session=True)
            procs[dst] = p.pid; open(dst + ".pid", "w").write(str(p.pid))
            L("start", os.path.basename(dst), "pid", p.pid, f"mem={m:.1f}G disk={d:.0f}G")
            time.sleep(5); continue
        elif time.time() - last_wait > 600:
            L(f"wait: mem={m:.1f}G disk={d:.0f}G"); last_wait = time.time()
    if not pend and not procs:
        L("queue empty, runner idle")
    time.sleep(20)
L("STOP seen; runner exits (workers keep running)")
