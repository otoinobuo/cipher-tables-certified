"""Run one queue job (own code). usage: q_worker.py JOBFILE(in q/running)
job json: {name, gen:[args for speedy_cnf.py], kto, proof, dto, split:[{layers:[..], values:[[lo,hi],...]}, ...], task}
Steps: generate CNF -> kissat (nice 17, timeout) -> SAT: verify model, record FOUND
-> UNSAT & proof: drat-trim (timeout) -> VERIFIED: sha256 of cnf/proof, delete proof, gzip cnf
-> kissat timeout / drat MEMOUT/TIMEOUT: if split dims remain, enqueue children (constraint added), record SPLIT.
All results appended to q/results.tsv. Memory limit comes from the runner (ulimit -v)."""
import sys, os, json, subprocess, time, hashlib, shutil
BASE = os.path.expanduser("~/exp_runs/speedy-alzette-20261120")
Q = os.path.join(BASE, "q")
PY = os.path.expanduser("~/explore/aradi/claasp_src/venv/bin/python")
KIS = os.path.expanduser("~/kissat/build/kissat")
DT = "/home/otoi/explore/aradi/shifted/tools/drat-trim"
jf = sys.argv[1]
J = json.load(open(jf))
name = J["name"]
R = os.path.join(BASE, "qruns")
os.makedirs(R, exist_ok=True)
cnf = os.path.join(R, name + ".cnf")
prf = os.path.join(R, name + ".drat")
out = os.path.join(R, name + ".out")
lg = open(os.path.join(R, name + ".log"), "a")


def L(*a):
    print(time.strftime("%F %T"), *a, file=lg, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def result(status, **kw):
    row = [time.strftime("%F %T"), J.get("task", ""), name, status] + [f"{k}={v}" for k, v in kw.items()]
    with open(os.path.join(Q, "results.tsv"), "a") as f:
        f.write("\t".join(map(str, row)) + "\n")
    L("RESULT", status, kw)


def split_children(reason):
    dims = J.get("split") or []
    if not dims:
        # fallback: split on a middle layer not yet constrained alone (values cover 0..32)
        used = [tuple(x[0]) for x in json.loads(J.get("sums", "[]"))]
        for lay in ([3], [4], [2], [5], [1], [6]):
            nl = 2 * int(J["gen"][J["gen"].index("--R") + 1])
            if tuple(lay) not in used and lay[0] < nl:
                dims = [{"layers": lay, "values": [[0, 2], [3, 4], [5, 6], [7, 8], [9, None]]}]
                break
    if not dims:
        result("UNRESOLVED", reason=reason)
        return
    d, rest = dims[0], dims[1:]
    sums = json.loads(J.get("sums", "[]"))
    for i, (lo, hi) in enumerate(d["values"]):
        cj = dict(J)
        cj["name"] = f"{name}_s{''.join(map(str, d['layers']))}v{i}"
        cj["sums"] = json.dumps(sums + [[d["layers"], lo, hi]])
        cj["split"] = rest
        cj["parent"] = name
        fn = os.path.join(Q, "pending", f"{J.get('prio', 50):03d}_{cj['name']}.json")
        json.dump(cj, open(fn, "w"))
    result("SPLIT", reason=reason, children=len(d["values"]), dim=d["layers"])


gen = [PY, "-I", os.path.join(BASE, "src/speedy_cnf.py")] + J["gen"] + (["--sums", J["sums"]] if J.get("sums") else []) + ["--out", cnf]
L("gen", " ".join(gen))
r = subprocess.run(["nice", "-n", "17"] + gen, capture_output=True, text=True)
L(r.stdout.strip(), r.stderr.strip())
if r.returncode != 0:
    result("GENFAIL")
    sys.exit(0)
cmd = ["nice", "-n", "17", "timeout", str(J["kto"]), KIS, "-q", cnf] + ([prf] if J.get("proof") else [])
t0 = time.time()
with open(out, "w") as fo:
    rc = subprocess.run(cmd, stdout=fo, stderr=subprocess.STDOUT).returncode
kt = round(time.time() - t0, 1)
L("kissat rc", rc, kt)
if rc == 10:
    v = subprocess.run(["nice", "-n", "17", PY, "-I", os.path.join(BASE, "src/verify_model.py"), cnf, out], capture_output=True, text=True)
    L(v.stdout)
    chk = [l for l in v.stdout.splitlines() if l.startswith("check:") or l.startswith("unsatisfied") or l.startswith("trail:")]
    result("FOUND_SAT", kissat_s=kt, detail=" | ".join(chk))
    if os.path.exists(prf):
        os.remove(prf)
elif rc == 20:
    if not J.get("proof"):
        result("UNSAT_NOPROOF", kissat_s=kt, cnf_sha=sha(cnf))
    else:
        t1 = time.time()
        d = subprocess.run(["nice", "-n", "17", "timeout", str(J["dto"]), DT, cnf, prf], capture_output=True, text=True)
        dtm = round(time.time() - t1, 1)
        dlog = os.path.join(R, name + ".drattrim")
        open(dlog, "w").write(d.stdout[-4000:] + d.stderr[-2000:])
        pbytes = os.path.getsize(prf)
        if "s VERIFIED" in d.stdout:
            ps = sha(prf)
            result("UNSAT_VERIFIED", kissat_s=kt, drat_s=dtm, proof_bytes=pbytes, cnf_sha=sha(cnf), proof_sha=ps)
            os.remove(prf)
        else:
            why = "MEMOUT" if "MEMOUT" in d.stdout + d.stderr else f"drat_rc{d.returncode}"
            L("drat-trim failed", why)
            os.remove(prf)
            split_children(f"UNSAT kissat {kt}s but drat {why} ({pbytes} bytes)")
else:
    if os.path.exists(prf):
        os.remove(prf)
    split_children(f"kissat rc={rc} after {kt}s")
if os.path.exists(cnf):
    subprocess.run(["gzip", "-f", cnf])
done = os.path.join(Q, "done", os.path.basename(jf))
shutil.move(jf, done)
