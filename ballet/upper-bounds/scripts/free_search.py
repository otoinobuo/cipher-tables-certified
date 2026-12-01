#!/usr/bin/env python3
"""(c) free search: R-round trail with weight <= k (target = current best - 1), nonzero input, Matsui-style
prefix/suffix bounds from known optimal B_j as hard clauses. DIMACS from ballet_sat.Model, solved by external
kissat (nice 15, timeout). SAT -> decode, check_trail, save (FOUND_ if below published)."""
import sys, os, json, time, subprocess, argparse
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import Model, Bj, check_states
from save import save
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
KISSAT = os.path.expanduser("~/kissat/build/kissat")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int); ap.add_argument("--R", type=int); ap.add_argument("--k", type=int)
ap.add_argument("--timeout", type=int, default=86400)
a = ap.parse_args(); n, R, k = a.n, a.R, a.k
M = Model(n, R, matsui=True, kmax=k + 1, solver="minisat22")
assum = M.assumptions(k, [])
clauses = list(M.cl) + list(M.tot.cnf.clauses)
for _, t in M.pre + M.suf: clauses += t.cnf.clauses
clauses += [[x] for x in assum] + [M.allbits]
tag = f"free_b{n}_R{R}_k{k}"; path = f"{RUN}/cnf/{tag}.cnf"
with open(path, "w") as f:
    f.write(f"p cnf {M.nv} {len(clauses)}\n")
    for c in clauses: f.write(" ".join(map(str, c)) + " 0\n")
M.solver.delete()
t0 = time.time()
p = subprocess.run(["timeout", str(a.timeout), "nice", "-n", "15", KISSAT, "-q", path], capture_output=True, text=True)
out = p.stdout.splitlines(); s = [l for l in out if l.startswith("s ")]
status = s[0].split()[1] if s else "UNKNOWN"
res = {"n": n, "R": R, "k": k, "status": status, "secs": round(time.time() - t0, 1), "end": time.strftime("%FT%T")}
if status == "SATISFIABLE":
    mod = set()
    for l in out:
        if l.startswith("v "): mod |= set(int(x) for x in l.split()[1:] if int(x) > 0)
    st = [sum(sum(1 << i for i, v in enumerate(word) if v in mod) << (M.w * (3 - j)) for j, word in enumerate(X)) for X in M.states]
    res["check"] = check_states(n, st); res["saved"] = save(n, st, f"free search weight<={k} with Matsui bounds (kissat)")[0]
os.remove(path)
json.dump(res, open(f"{RUN}/results/{tag}.json".replace("results/free", "results/run_free"), "w"), indent=1)
print(json.dumps(res))
