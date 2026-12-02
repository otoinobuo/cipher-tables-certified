#!/usr/bin/env python3
"""Counter-encoding check for every verified Ballet CNF (8-round queues incl. window lemmas, window-transfer runs).

For each instance:
 (1) Tie to the file: the artifact's own cnfgen.py is run with a stand-in for ballet_run that returns CLAASP's real
     variable list and clause count for (N, R, k) (dumped once from CLAASP by enccheck_dump_claasp.py; files b{N}_R{R}_k{k}.json in CLAASPDIR).  The published CNF must
     have the same 'p cnf' line, a clause body whose SHA-256 equals that of CLAASP's clauses, and, after it, exactly the
     regenerated counter clauses (totalizer merges, weight bound, window clauses, cube constraints).
 (2) Completeness: every counter clause is checked by enumeration of counts (enccheck_core) under the intended meaning
     O[t] <-> count(leaves of O) >= t+1, the leaves being CLAASP's hw_modadd_{r}_* variables of each round.
 (3) Every counter clause that is not valid under that meaning must be implied by one intended constraint read from
     the header: total weight <= k; for windows=True each window of L = 3..7 consecutive rounds (L < R) >= B_L with
     B = {3:2, 4:6, 5:10, 6:19, 7:26} (the proved window lemmas); and each cube constraint lo <= sum W_r <= hi.
     The leaf sets are derived from CLAASP's variable names, not from cnfgen.
 So every characteristic of weight <= k satisfying the window lemmas and the cube constraints extends to a model of
 the counter clauses: the counter part removes nothing that the header does not exclude.
usage: enccheck_ballet.py CLAASPDIR CNFGEN128 CNFGEN256 {queue RUNDIR | wt RUNDIR} [--jobs n] [--limit n] [--mutant M]
mutants: merge_up (upward merge clause claims one more), window_B (B_4 = 7), cons_hi (hi bound one lower)."""
import sys, os, re, ast, gzip, json, hashlib, types, importlib.util, tempfile, multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enccheck_core import Checker, justified

BREF = {3: 2, 4: 6, 5: 10, 6: 19, 7: 26}
args = sys.argv[1:]
def opt(name, d=None):
    if name in args: i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return d
JOBS = int(opt("--jobs", "6")); LIMIT = int(opt("--limit", "0")); MUT = opt("--mutant")
CD, G128, G256, MODE, RUN = args
VALID = {}  # shared structural cache per process

_claasp = {}
def claasp(N, R, k):
    key = (N, R, k)
    if key not in _claasp: _claasp[key] = json.load(open(f"{CD}/b{N}_R{R}_k{k}.json"))
    return _claasp[key]

fake = types.ModuleType("ballet_run")
def fake_build(n, kb, R, k):
    d = claasp(n, R, k)
    return None, None, d["variables"], f"p cnf {d['nv']} {d['nc']}\n" + "\n".join(["b"] * d["nc"])
fake.build = fake_build
sys.modules["ballet_run"] = fake

_mods = {}
def cnfgen(N):
    if N not in _mods:
        spec = importlib.util.spec_from_file_location(f"cnfgen{N}", G128 if N == 128 else G256)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        if MUT == "window_B": m.BWIN = dict(m.BWIN); m.BWIN[4] = 7
        if MUT == "cons_hi": m.le = lambda U, v: [[-U[v - 1]]] if 1 <= v <= len(U) else []
        orig = m.Ext.merge
        if MUT == "merge_up":
            def orig(s, A, B):   # copy of Ext.merge with one wrong upward clause
                p, q = len(A), len(B); mm = min(p + q, s.cap); O = [s.var() for _ in range(mm)]
                for i in range(p + 1):
                    for j in range(q + 1):
                        if i + j >= 1:
                            c = []
                            if i: c.append(-A[i - 1])
                            if j: c.append(-B[j - 1])
                            c.append(O[min(i + j + (1 if (i, j) == (1, 1) else 0), mm) - 1]); s.cl.append(c)
                        kk = i + j + 1
                        if kk <= mm:
                            c = [-O[kk - 1]]
                            if i < p: c.append(A[i])
                            if j < q: c.append(B[j])
                            s.cl.append(c)
                return O
        def merge(s, A, B):
            ck = s._ck
            def lset(V):
                L = ck.sem[V[0]][0] if V[0] in ck.sem else ck.leaf(V[0])[0]
                for t, x in enumerate(V): assert ck.sem.get(x, (L, t)) == (L, t) or len(V) == 1
                return L
            LA, LB = lset(A), lset(B)
            assert LA.isdisjoint(LB)
            O = orig(s, A, B); L = LA | LB
            for t, o in enumerate(O): ck.sem[o] = (L, t)
            return O
        m.Ext.merge = merge
        _mods[N] = m
    return _mods[N]

def parse(name, header):
    if MODE == "wt":
        N, L, S = map(int, re.fullmatch(r"b(\d+)_L(\d+)_s(\d+)", name).groups())
        return N, 8, (36 if N == 128 else 37), False, [[list(range(S, S + L)), 0, BREF[L] - 1]]
    m = re.match(r"c ballet-(\d+)/\d+ R=(\d+) k<=(\d+) windows=(\w+) cons=(.*) job=(\S+)", header)
    assert m and m.group(6) == name, header
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4) == "True", ast.literal_eval(m.group(5))

def one(item):
    name, path = item
    with gzip.open(path, "rt") as f:
        header = f.readline().rstrip("\n"); pline = f.readline().rstrip("\n")
        N, R, k, win, cons = parse(name, header)
        d = claasp(N, R, k)
        h = hashlib.sha256()
        for _ in range(d["nc"]): h.update(f.readline().encode())
        tail = [l.rstrip("\n") for l in f]
    res = {"name": name, "N": N, "R": R, "k": k, "problems": []}
    P = res["problems"]
    if h.hexdigest() != d["body_sha"]: P.append("CLAASP body differs")
    # regenerate
    m = cnfgen(N); ck = Checker(); ck.valid_cache = VALID
    m.Ext._ck = ck
    fd, tmp = tempfile.mkstemp(dir="/dev/shm", suffix=".cnf"); os.close(fd)
    m.build(R, k, win, cons, tmp, header="x")
    with open(tmp) as f:
        f.readline(); gp = f.readline().rstrip("\n")
        for _ in range(d["nc"]): f.readline()
        gtail = [l.rstrip("\n") for l in f]
    os.remove(tmp)
    if gp != pline: P.append(f"p line {pline!r} != regenerated {gp!r}")
    if gtail != tail: P.append(f"tail differs ({len(tail)} vs {len(gtail)} clauses)")
    res["counter_clauses"] = len(tail)
    # intended constraints, leaf sets from CLAASP names (rounds 1-based r <-> hw_modadd_{r-1}_*)
    idx = {v: i + 1 for i, v in enumerate(d["variables"])}
    W = [frozenset(idx[v] for v in d["variables"] if re.fullmatch(rf"hw_modadd_{r}_\d+_\d+", v)) for r in range(R)]
    rs = lambda rounds: frozenset().union(*[W[r - 1] for r in rounds])
    intended = [(rs(range(1, R + 1)), None, k)]
    if win:
        for L, B in BREF.items():
            if L < R:
                for s in range(1, R - L + 2): intended.append((rs(range(s, s + L)), B, None))
    for rounds, lo, hi in cons: intended.append((rs(rounds), lo if lo else None, hi))
    # semantic check of the regenerated counter clauses (== the file's, if (1) passed)
    for x in set().union(*W): ck.leaf(x)
    nvalid = ncons = 0
    for line in gtail:
        cl = [int(t) for t in line.split()[:-1]]
        r = ck.check_clause(cl)
        if r[0] == "valid": nvalid += 1; continue
        ncons += 1
        if not justified(r, intended): P.append(f"unjustified clause {cl[:4]} region {r[0]} min/max {r[2:] if len(r) > 2 else ''}")
    res["valid"] = nvalid; res["constraints"] = ncons
    return res

if __name__ == "__main__":
    items = []
    if MODE == "queue":
        for l in open(f"{RUN}/q/results.tsv"):
            p = l.rstrip("\n").split("\t")
            if len(p) > 3 and p[3] == "UNSAT_VERIFIED": items.append((p[2], f"{RUN}/qruns/{p[2]}.cnf.gz"))
    else:
        for l in open(f"{RUN}/results.tsv"):
            p = l.rstrip("\n").split("\t")
            if len(p) > 2 and p[2] == "UNSAT_VERIFIED": items.append((p[1], f"{RUN}/runs/{p[1]}.cnf.gz"))
    if LIMIT: items = items[:LIMIT]
    bad = 0; n = 0; tot = {"counter_clauses": 0, "valid": 0, "constraints": 0}
    with mp.Pool(JOBS) as pool:
        for r in pool.imap_unordered(one, items, chunksize=4):
            n += 1
            for kk in tot: tot[kk] += r.get(kk, 0)
            if r["problems"]:
                bad += 1
                if bad <= 20: print("FAIL", r["name"], "; ".join(r["problems"][:3]), flush=True)
    print(f"{MODE} {RUN}{' mutant=' + MUT if MUT else ''}: instances {n}, counter clauses {tot['counter_clauses']} "
          f"(valid under the intended meaning {tot['valid']}, constraints {tot['constraints']}), failing instances {bad} -> "
          + ("OK" if bad == 0 and n == len(items) and n > 0 else "PROBLEMS"))
    sys.exit(0 if bad == 0 and n > 0 else 1)
