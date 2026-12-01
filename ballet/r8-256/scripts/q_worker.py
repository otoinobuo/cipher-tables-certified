#!/usr/bin/env python3
"""One campaign job (own code). usage: q_worker.py JOBFILE (in q/running)
job: {name, R, k, windows, cons:[[rounds,lo,hi],...], kto, dto, split:[[rounds],...], kind}
CNF -> kissat + DRAT (timeout kto) -> UNSAT: drat-trim (timeout dto) -> VERIFIED: record shas, delete proof, gzip CNF
-> SAT: decode + check_trail, record FOUND_SAT, touch q/FOUND_SAT
-> kissat timeout or drat-trim fail/MEMOUT/timeout: split on next dim (exhaustive values {0..8, >=9}) -> children to q/pending
Results: q/results.tsv. Memory: RLIMIT_AS per child (kissat KCAP, drat-trim DCAP, drat-trim needs a slot lock)."""
import sys, os, json, subprocess, time, hashlib, shutil, resource, fcntl, glob
BASE = os.path.expanduser("~/exp_runs/ballet-r8-256-20261127")
Q = f"{BASE}/q"; RUNS = f"{BASE}/qruns"
sys.path.insert(0, f"{BASE}/scripts")
import cnfgen
KIS = os.path.expanduser("~/kissat/build/kissat")
DT = os.path.expanduser("~/explore/aradi/shifted/tools/drat-trim")
PY = os.path.expanduser("~/explore/aradi/claasp_src/venv/bin/python")
KCAP = 1536 << 20; DCAP = 7 << 30; DSLOTS = 2
VALUES = [[v, v] for v in range(9)] + [[9, None]]
jf = sys.argv[1]; J = json.load(open(jf)); name = J["name"]
os.makedirs(RUNS, exist_ok=True)
cnf = f"{RUNS}/{name}.cnf"; prf = f"{RUNS}/{name}.drat"; out = f"{RUNS}/{name}.out"
lg = open(f"{RUNS}/{name}.log", "a")
def L(*a): print(time.strftime("%F %T"), *a, file=lg, flush=True)
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
def result(status, **kw):
    row = [time.strftime("%F %T"), J.get("kind", ""), name, status] + [f"{k}={v}" for k, v in kw.items()]
    with open(f"{Q}/results.tsv", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.write("\t".join(map(str, row)) + "\n")
    L("RESULT", status, kw)
def run(cmd, cap, to, stdout, lk=None):
    def pre(): resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
    t0 = time.time()
    p = subprocess.Popen(["timeout", str(to)] + cmd, stdout=stdout, stderr=subprocess.STDOUT, preexec_fn=pre)
    open(f"{jf}.child", "w").write(str(p.pid))
    if lk is not None:
        time.sleep(0.5); lk.close()
    _, st, ru = os.wait4(p.pid, 0)
    os.remove(f"{jf}.child")
    return os.waitstatus_to_exitcode(st), ru.ru_utime, ru.ru_maxrss, time.time() - t0

def active():
    """CPU-using solver processes of this campaign (kissat or drat-trim, any worker version)."""
    n = 0
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try: a = open(f"/proc/{d}/cmdline", "rb").read().split(b"\0")
        except Exception: continue
        if a and a[0] in (KIS.encode(), DT.encode()) and any(BASE.encode() in x for x in a[1:]): n += 1
    return n
def memavail_gb():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1]) / 1048576
    return 0
SPEEDY_RES = os.path.expanduser("~/exp_runs/speedy-alzette-20261120/proofrun/RESERVE_GB")
def speedy_reserve_left():
    """GB the running SPEEDY drat-trim may still grow into (reservation minus its current RSS)."""
    try: res = float(open(SPEEDY_RES).read())
    except Exception: return 0.0
    rss = 0
    for d in os.listdir("/proc"):
        if not d.isdigit(): continue
        try:
            a = open(f"/proc/{d}/cmdline", "rb").read().split(b"\0")
            if a and a[0] == DT.encode() and not any(BASE.encode() in x for x in a[1:]):
                for l in open(f"/proc/{d}/status"):
                    if l.startswith("VmRSS"): rss += int(l.split()[1]) / 1048576
        except Exception: continue
    return max(0.0, res - rss)
def gate(kind):
    """Wait for a CPU token. kind 'kis' yields to any worker waiting to verify; 'drat' also needs >= 8 GB free."""
    wf = f"{jf}.w{kind}"; open(wf, "w").close()
    while True:
        try: B = int(open(f"{Q}/BUDGET").read())
        except Exception: B = 8
        lk = open(f"{Q}/gate.lock", "w"); fcntl.flock(lk, fcntl.LOCK_EX)
        ok = active() < B
        if ok and kind == "kis": ok = (not glob.glob(f"{Q}/running/*.wdrat")) or memavail_gb() < 8 + speedy_reserve_left()  # drat blocked by memory: let small kissats use the CPU
        if ok and kind == "drat": ok = memavail_gb() >= 8 + speedy_reserve_left()
        if ok:
            os.remove(wf); return lk
        lk.close(); time.sleep(10)
def finish(dest):
    shutil.move(jf, f"{Q}/done/{os.path.basename(jf)}{dest}")
def split(reason):
    dims = J.get("split") or []
    if not dims:
        result("UNRESOLVED", reason=reason); finish(".unresolved"); return
    d, rest = dims[0], dims[1:]
    kids = []
    for lo, hi in VALUES:
        cj = dict(J); cj["cons"] = J["cons"] + [[d, lo, hi]]; cj["split"] = rest
        tag = "".join(map(str, d)); cj["name"] = f"{name}_w{tag}{'e%d' % lo if hi is not None else 'ge%d' % lo}"
        cj.pop("prio", None)
        json.dump(cj, open(f"{Q}/pending/{cj['name']}.json", "w")); kids.append(cj["name"])
    result("SPLIT", reason=reason, dim="W" + "+W".join(map(str, d)), children=",".join(kids)); finish(".split")
def rm(p):
    if os.path.exists(p): os.remove(p)

L("start", json.dumps(J))
hdr = f"ballet-256/256 R={J['R']} k<={J['k']} windows={J['windows']} cons={J['cons']} job={name}"
variables, W = cnfgen.build(J["R"], J["k"], J["windows"], J["cons"], cnf, hdr)
vj = f"{RUNS}/vars_R{J['R']}_k{J['k']}.json"
if not os.path.exists(vj): json.dump({"variables": variables, "W": W}, open(vj, "w"))
csha = sha(cnf)
with open(out, "w") as fo:
    rc, ku, krss, kw = run([KIS, "-q", cnf, prf], KCAP, J["kto"], fo, gate("kis"))
st = ""
for l in open(out):
    if l.startswith("s "): st = l.split()[1]; break
L("kissat", st, rc, round(ku, 1), krss)
if st == "SATISFIABLE":
    rm(prf)
    chk = subprocess.run([PY, "-I", f"{BASE}/scripts/decode.py", vj, out], capture_output=True, text=True).stdout.strip()
    result("FOUND_SAT", cnf_sha=csha, kissat_s=round(ku, 1), check=chk)
    with open(f"{Q}/FOUND_SAT", "a") as f: f.write(f"{name}\t{chk}\n")
    subprocess.run(["gzip", "-f", out]); subprocess.run(["gzip", "-f", cnf]); finish(".sat")
elif st == "UNSATISFIABLE":
    pmb = os.path.getsize(prf) >> 20
    lk = gate("drat")
    with open(f"{RUNS}/{name}.drattrim", "w") as fo:
        drc, du, drss, dw = run([DT, cnf, prf, "-t", str(J["dto"])], DCAP, J["dto"] + 60, fo, lk)
    txt = open(f"{RUNS}/{name}.drattrim", errors="replace").read()
    if "s VERIFIED" in txt and "NOT VERIFIED" not in txt:
        psha = sha(prf); rm(prf)
        result("UNSAT_VERIFIED", cnf_sha=csha, proof_sha=psha, proof_MB=pmb, kissat_s=round(ku, 1), kissat_rss_kB=krss,
               drat_s=round(du, 1), drat_rss_kB=drss)
        subprocess.run(["gzip", "-f", cnf]); rm(out); finish(".ok")
    else:
        rm(prf); rm(cnf)
        why = "drat_memout" if drc != 0 and ("memory" in txt.lower() or drc in (134, 137, -6)) else f"drat_fail_rc{drc}"
        L("drat-trim not verified", drc, txt[-500:])
        split(f"{why}:kissat_s={round(ku,1)},proof_MB={pmb}")
else:
    pmb = (os.path.getsize(prf) >> 20) if os.path.exists(prf) else 0
    rm(prf); rm(cnf); rm(out)
    split(f"kissat_timeout:rc={rc},kissat_s={round(ku,1)},proof_MB={pmb}")
