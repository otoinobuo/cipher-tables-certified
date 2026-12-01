#!/usr/bin/env python3
"""Independent (non-CLAASP) SAT encoding of Ballet single-key XOR-differential trails.
Lipmaa-Moriai per modular addition, Sinz sequential counter for sum(weight bits) <= k.
Decodes SAT models and re-checks them with check_trail.py."""
import sys, os, json, time, subprocess, argparse
RUN = os.path.expanduser("~/exp_runs/ballet-recheck-20261115")
sys.path.insert(0, f"{RUN}/scripts")
import check_trail
SOLVERS = {"kissat": os.path.expanduser("~/kissat/build/kissat"), "cadical": os.path.expanduser("~/cadical/build/cadical")}

class CNF:
    def __init__(s): s.n = 0; s.cl = []
    def var(s): s.n += 1; return s.n
    def word(s, w): return [s.var() for _ in range(w)]  # index 0 = LSB
    def add(s, c): s.cl.append(c)

def xor3(cnf, a, b, c):  # a ^ b ^ c = 0
    for x in (0, 1):
        for y in (0, 1):
            z = x ^ y ^ 1  # forbidden assignment has odd parity
            cnf.add([a if x == 0 else -a, b if y == 0 else -b, c if z == 0 else -c])

def rotl_idx(word, r, w):  # returns list of vars of rotl(word, r)
    return [word[(j - r) % w] for j in range(w)]

def modadd(cnf, a, b, c, w, dvars):
    # LSB: a0^b0^c0 = 0
    xor3(cnf, a[0], b[0], c[0])
    for i in range(w - 1):
        d = cnf.var(); dvars.append(d)
        x, y, z = a[i], b[i], c[i]
        # not d -> x=y=z
        cnf.add([d, -x, y]); cnf.add([d, x, -y]); cnf.add([d, -x, z]); cnf.add([d, x, -z])
        # d -> not all equal
        cnf.add([-d, x, y, z]); cnf.add([-d, -x, -y, -z])
        # not d -> a[i+1]^b[i+1]^c[i+1]^b[i] = 0
        q = [a[i + 1], b[i + 1], c[i + 1], b[i]]
        for m in range(16):
            bits = [(m >> t) & 1 for t in range(4)]
            if sum(bits) % 2 == 1:  # forbidden: odd parity
                cnf.add([d] + [q[t] if bits[t] == 0 else -q[t] for t in range(4)])

def seq_counter_le(cnf, xs, k):
    n = len(xs)
    if k == 0:
        for x in xs: cnf.add([-x])
        return
    s = [[cnf.var() for _ in range(k)] for _ in range(n)]
    cnf.add([-xs[0], s[0][0]])
    for j in range(1, k): cnf.add([-s[0][j]])
    for i in range(1, n):
        cnf.add([-xs[i], s[i][0]]); cnf.add([-s[i - 1][0], s[i][0]])
        for j in range(1, k):
            cnf.add([-xs[i], -s[i - 1][j - 1], s[i][j]]); cnf.add([-s[i - 1][j], s[i][j]])
        cnf.add([-xs[i], -s[i - 1][k - 1]])

def build(n, R, k):
    w = n // 4
    cnf = CNF()
    X = [cnf.word(w) for _ in range(4)]
    states = [X]; dvars = []
    cnf.add([v for word in X for v in word])  # nonzero input difference
    for r in range(R):
        x0, x1, x2, x3 = X
        t = cnf.word(w)
        for i in range(w): xor3(cnf, x1[i], x2[i], t[i])
        y1 = cnf.word(w); y2 = cnf.word(w)
        modadd(cnf, rotl_idx(x0, 6, w), rotl_idx(t, 9, w), y1, w, dvars)
        modadd(cnf, rotl_idx(x3, 15, w), rotl_idx(t, 14, w), y2, w, dvars)
        X = [x1, y1, y2, x2]  # key difference 0; final swap is a bit permutation and does not change weight
        states.append(X)
    seq_counter_le(cnf, dvars, k)
    return cnf, states

def val(model, word):
    return sum(1 << i for i, v in enumerate(word) if model.get(v, False))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=128); ap.add_argument("--rounds", type=int, required=True)
    ap.add_argument("--k", type=int, required=True); ap.add_argument("--solver", default="kissat")
    ap.add_argument("--timeout", type=int, default=3600)
    a = ap.parse_args()
    tag = f"indep_b{a.n}_{a.rounds}R_k{a.k}_{a.solver}"
    cnf, states = build(a.n, a.rounds, a.k)
    path = f"{RUN}/cnf/{tag}.cnf"; os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(f"p cnf {cnf.n} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["timeout", str(a.timeout), "nice", "-n", "15", SOLVERS[a.solver], "-q", path], capture_output=True, text=True)
    dt = time.time() - t0
    out = p.stdout.splitlines()
    s = [l for l in out if l.startswith("s ")]
    status = s[0].split()[1] if s else "UNKNOWN"
    res = {"encoding": "independent-LM", "n": a.n, "key": a.n, "rounds": a.rounds, "k": a.k, "solver": a.solver, "status": status,
           "solve_s": round(dt, 1), "vars": cnf.n, "clauses": len(cnf.cl), "end": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if status == "SATISFIABLE":
        model = {}
        for l in out:
            if l.startswith("v "):
                for x in l.split()[1:]:
                    x = int(x)
                    if x: model[abs(x)] = x > 0
        w = a.n // 4
        ints = [sum(val(model, st[j]) << (w * (3 - j)) for j in range(4)) for st in states]
        # convert to the CLAASP/paper convention: last state with final swap omitted
        last = check_trail.split(ints[-1], a.n)
        outs = ints[1:-1] + [(last[1] << 3 * w) | (last[0] << 2 * w) | (last[3] << w) | last[2]]
        res["plaintext"] = hex(ints[0]); res["round_outputs"] = [hex(x) for x in outs]
        res["independent"] = check_trail.check(a.n, ints[0], outs)
    os.remove(path)
    os.makedirs(f"{RUN}/results", exist_ok=True)
    json.dump(res, open(f"{RUN}/results/{tag}.json", "w"), indent=1)
    print(json.dumps(res))

if __name__ == "__main__":
    main()
