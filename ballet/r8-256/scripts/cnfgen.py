#!/usr/bin/env python3
"""CNF builder for the campaign (own code; reuses CLAASP via ballet_run.build).
build(R, k, windows, cons, path): CLAASP SatXorDifferentialModel (256/256, R rounds, weight<=k, key diff 0, pt diff != 0)
 + totalizer over CLAASP hw_modadd_r_* (W_r, r=1..R, 1-based)
 + if windows: every L consecutive rounds >= B_L (L=3..7, L<R)   [lemmas L3..L7]
 + cons: list of [rounds(list, 1-based), lo, hi(or None)] meaning lo <= sum W_r over rounds <= hi.
Returns (variables, W) where W = per-round lists of CLAASP var ids."""
import sys, os, re
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-recheck-20261115/scripts"))
import ballet_run

BWIN = {3: 2, 4: 6, 5: 10, 6: 19, 7: 26}

class Ext:
    def __init__(s, nv, cap): s.n = nv; s.cl = []; s.cap = cap
    def var(s): s.n += 1; return s.n
    def merge(s, A, B):
        p, q = len(A), len(B); m = min(p + q, s.cap)
        O = [s.var() for _ in range(m)]
        for i in range(p + 1):
            for j in range(q + 1):
                if i + j >= 1:
                    c = []
                    if i: c.append(-A[i - 1])
                    if j: c.append(-B[j - 1])
                    c.append(O[min(i + j, m) - 1]); s.cl.append(c)
                k = i + j + 1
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

def ge(U, v): return [] if v <= 0 else ([[U[v - 1]]] if v <= len(U) else [[]])
def le(U, v): return [[-U[v]]] if v < len(U) else []

def build(R, k, windows, cons, path, header=""):
    cipher, model, variables, dimacs = ballet_run.build(256, 256, R, k)
    lines = dimacs.strip().split("\n"); nv, nc = map(int, lines[0].split()[2:4]); body = lines[1:]
    idx = {v: i + 1 for i, v in enumerate(variables)}
    W = [[idx[v] for v in variables if re.fullmatch(rf"hw_modadd_{r}_\d+_\d+", v)] for r in range(R)]
    assert W[0] and all(len(w) == len(W[0]) for w in W), [len(w) for w in W]
    e = Ext(nv, k + 1)
    U = [e.tot(w) for w in W]
    S = {}
    for i in range(R):
        S[(i, i)] = U[i]
        for j in range(i + 1, R): S[(i, j)] = e.merge(S[(i, j - 1)], U[j])
    extra = le(S[(0, R - 1)], k)
    if windows:
        for (i, j), Sv in S.items():
            L = j - i + 1
            if L in BWIN and L < R: extra += ge(Sv, BWIN[L])
    for rounds, lo, hi in cons:
        rs = sorted(r - 1 for r in rounds)
        if rs == list(range(rs[0], rs[-1] + 1)): Uc = S[(rs[0], rs[-1])]
        else:
            Uc = U[rs[0]]
            for r in rs[1:]: Uc = e.merge(Uc, U[r])
        extra += ge(Uc, lo)
        if hi is not None: extra += le(Uc, hi)
    allc = e.cl + extra
    with open(path, "w") as f:
        f.write(f"c {header}\n")
        f.write(f"p cnf {e.n} {nc + len(allc)}\n")
        f.write("\n".join(body) + "\n")
        for x in allc: f.write(" ".join(map(str, x)) + " 0\n")
    return variables, W
