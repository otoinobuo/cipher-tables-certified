#!/usr/bin/env python3
"""Ballet-128/128 8R single-key XOR-differential: CLAASP SatXorDifferentialModel CNF (weight <= K)
+ own totalizer layer over CLAASP's hw_modadd_* variables (per-round weight W_r, r=1..8)
+ Matsui-type window lemmas (any L consecutive rounds >= B_L, L=3..7, from the reproduced R-round optima)
+ cube constraints on (W1, W8).
Usage: gen_cubes.py --k 36 --out DIR [--no-windows] [--only NAME ...]
Writes DIR/<cube>.cnf and DIR/vars.json (CLAASP variable list, for decoding)."""
import sys, os, json, argparse, re, time
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-recheck-20261115/scripts"))
import ballet_run

R = 8
BWIN = {3: 2, 4: 6, 5: 10, 6: 19, 7: 26}   # reproduced 128/128 optima R3..R7 (UNSAT at B-1, kissat, 2026-11-15)
CAP = 37

class Ext:
    def __init__(s, nv): s.n = nv; s.cl = []
    def var(s): s.n += 1; return s.n
    def merge(s, A, B):
        """A, B unary (A[i-1] <-> sum>=i), returns O with cap CAP, both directions."""
        p, q = len(A), len(B); m = min(p + q, CAP)
        O = [s.var() for _ in range(m)]
        for i in range(p + 1):
            for j in range(q + 1):
                if i + j >= 1:   # a_i & b_j -> o_{min(i+j,m)}
                    c = []
                    if i: c.append(-A[i - 1])
                    if j: c.append(-B[j - 1])
                    c.append(O[min(i + j, m) - 1]); s.cl.append(c)
                k = i + j + 1    # o_k -> a_{i+1} | b_{j+1}
                if k <= m:
                    c = [-O[k - 1]]
                    if i < p: c.append(A[i])
                    if j < q: c.append(B[j])
                    s.cl.append(c)
        return O
    def tot(s, xs):
        if len(xs) == 1: return [xs[0]]
        h = len(xs) // 2
        return s.merge(s.tot(xs[:h]), s.tot(xs[h:]))

def ge(U, v):  # sum >= v
    return [] if v <= 0 else [[U[v - 1]]] if v <= len(U) else [[]]
def le(U, v):  # sum <= v
    return [[-U[v]]] if v < len(U) else []

def cubes():
    out = []
    for a in range(11):
        for b in range(11):
            if a + b <= 17: out.append((f"c{a:02d}_{b:02d}", ("eq", a, b)))
    out += [("x_w1ge11", ("w1ge11",)), ("x_w8ge11", ("w8ge11",)), ("x_sumge18", ("sumge18",))]
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=36); ap.add_argument("--out", required=True)
    ap.add_argument("--no-windows", action="store_true"); ap.add_argument("--only", nargs="*")
    ap.add_argument("--custom", help="extra cube 'name:w1=11,w8=6' for sanity checks")
    a = ap.parse_args()
    t0 = time.time()
    cipher, model, variables, dimacs = ballet_run.build(128, 128, R, a.k)
    lines = dimacs.strip().split("\n"); nv, nc = map(int, lines[0].split()[2:4]); body = lines[1:]
    idx = {v: i + 1 for i, v in enumerate(variables)}
    W = [[idx[v] for v in variables if re.fullmatch(rf"hw_modadd_{r}_\d+_\d+", v)] for r in range(R)]
    assert all(len(w) == 64 for w in W), [len(w) for w in W]
    e = Ext(nv)
    U = [e.tot(w) for w in W]
    S = {}
    for i in range(R):
        S[(i, i)] = U[i]
        for j in range(i + 1, R): S[(i, j)] = e.merge(S[(i, j - 1)], U[j])
    common = []
    common += le(S[(0, R - 1)], a.k)
    if not a.no_windows:
        for (i, j), Sv in S.items():
            L = j - i + 1
            if L in BWIN: common += ge(Sv, BWIN[L])
    U18 = e.merge(U[0], U[R - 1])
    base_cl = e.cl
    os.makedirs(a.out, exist_ok=True)
    json.dump({"variables": variables, "k": a.k, "windows": not a.no_windows, "claasp_vars": nv,
               "W": W}, open(f"{a.out}/vars.json", "w"))
    cl = cubes()
    if a.custom:
        name, spec = a.custom.split(":"); d = dict(x.split("=") for x in spec.split(","))
        cl = [(name, ("eq", int(d["w1"]), int(d["w8"])))]
    n = 0
    for name, c in cl:
        if a.only and name not in a.only: continue
        if c[0] == "eq": extra = ge(U[0], c[1]) + le(U[0], c[1]) + ge(U[R - 1], c[2]) + le(U[R - 1], c[2])
        elif c[0] == "w1ge11": extra = ge(U[0], 11)
        elif c[0] == "w8ge11": extra = le(U[0], 10) + ge(U[R - 1], 11)
        else: extra = le(U[0], 10) + le(U[R - 1], 10) + ge(U18, 18)
        allc = base_cl + common + extra
        with open(f"{a.out}/{name}.cnf", "w") as f:
            f.write(f"c ballet-128/128 8R claasp-model k<={a.k} windows={not a.no_windows} cube={name} {c}\n")
            f.write(f"p cnf {e.n} {nc + len(allc)}\n")
            f.write("\n".join(body) + "\n")
            for x in allc: f.write(" ".join(map(str, x)) + " 0\n")
        n += 1
    print(json.dumps({"cubes_written": n, "claasp_vars": nv, "claasp_clauses": nc, "total_vars": e.n,
                      "extra_clauses_common": len(base_cl) + len(common), "s": round(time.time() - t0, 1)}))

if __name__ == "__main__":
    main()
