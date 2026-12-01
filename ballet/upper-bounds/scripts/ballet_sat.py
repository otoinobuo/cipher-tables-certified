#!/usr/bin/env python3
"""Ballet single-key XOR-differential trail SAT model (independent of CLAASP), incremental via pysat.
Encoding = scripts/indep_enc.py of ballet-recheck-20261115 (Lipmaa-Moriai per modadd), plus:
 - fixing any round state by assumptions (internal convention, see below),
 - incremental totalizer for sum(weight) <= k,
 - optional Matsui-style partial-sum bounds (prefix/suffix) from known optimal B_j.
Internal state convention: state r = input of round r as int x0<<3w|x1<<2w|x2<<w|x3; state R = output of the last
round WITH the swap (X0'=X1, X1'=add1, X2'=add2, X3'=X2). The paper/CLAASP output of the last round is the
swap-omitted version (y1,y0,y3,y2); to_paper() converts. All weights are checked by check_trail.py."""
import os, sys, time, threading
from pysat.solvers import Solver
from pysat.card import ITotalizer
OLD = os.path.expanduser("~/exp_runs/ballet-recheck-20261115")
sys.path.insert(0, f"{OLD}/scripts"); import check_trail
ROT = (6, 9, 15, 14)
BOPT = {128: [0, 0, 0, 2, 6, 10, 19, 26, 37, 46], 256: [0, 0, 0, 2, 6, 10, 19, 26, 38]}  # B[j] = optimum for j rounds

def Bj(n, j):
    b = BOPT[n]
    if j < len(b): return b[j]
    return max(Bj(n, a) + Bj(n, j - a) for a in range(1, j))

class Model:
    def __init__(s, n, R, matsui=False, solver="cadical195", kmax=None):
        s.n, s.R, s.w = n, R, n // 4
        s.nv = 0; s.cl = []
        w = s.w
        X = [s.word() for _ in range(4)]
        s.states = [X]; s.dv = []  # dv[r] = list of weight vars of round r
        for r in range(R):
            x0, x1, x2, x3 = X
            t = s.word()
            for i in range(w): s.xor3(x1[i], x2[i], t[i])
            y1, y2 = s.word(), s.word()
            d = []
            s.modadd(s.rot(x0, ROT[0]), s.rot(t, ROT[1]), y1, d)
            s.modadd(s.rot(x3, ROT[2]), s.rot(t, ROT[3]), y2, d)
            s.dv.append(d)
            X = [x1, y1, y2, x2]; s.states.append(X)
        s.allbits = [v for word in s.states[0] for v in word]
        s.solver_name = solver
        s.solver = Solver(name=solver, bootstrap_with=s.cl)
        allw = [v for d in s.dv for v in d]
        s.kmax = kmax if kmax is not None else len(allw)
        s.tot = ITotalizer(lits=allw, ubound=s.kmax, top_id=s.nv)
        s.nv = s.tot.top_id
        s.solver.append_formula(s.tot.cnf.clauses)
        if matsui: s.add_matsui()
    def var(s): s.nv += 1; return s.nv
    def word(s): return [s.var() for _ in range(s.w)]
    def rot(s, word, r): return [word[(j - r) % s.w] for j in range(s.w)]
    def xor3(s, a, b, c):
        for x in (0, 1):
            for y in (0, 1):
                z = x ^ y ^ 1
                s.cl.append([a if x == 0 else -a, b if y == 0 else -b, c if z == 0 else -c])
    def modadd(s, a, b, c, d):
        s.xor3(a[0], b[0], c[0])
        for i in range(s.w - 1):
            e = s.var(); d.append(e)
            x, y, z = a[i], b[i], c[i]
            s.cl += [[e, -x, y], [e, x, -y], [e, -x, z], [e, x, -z], [-e, x, y, z], [-e, -x, -y, -z]]
            q = [a[i + 1], b[i + 1], c[i + 1], b[i]]
            for m in range(16):
                bits = [(m >> t) & 1 for t in range(4)]
                if sum(bits) % 2 == 1:
                    s.cl.append([e] + [q[t] if bits[t] == 0 else -q[t] for t in range(4)])
    def add_matsui(s):
        """Window bounds via totalizers on each window of consecutive rounds is too big; use prefix and suffix
        totalizers: weight(rounds 0..r) <= K - B[R-1-r], weight(rounds r..R-1) <= K - B[r]. K is set per solve
        through assumptions on these totalizers (stored, applied in assumptions())."""
        s.pre, s.suf = [], []
        for r in range(s.R - 1):
            lits = [v for d in s.dv[:r + 1] for v in d]
            t = ITotalizer(lits=lits, ubound=s.kmax, top_id=s.nv); s.nv = t.top_id
            s.solver.append_formula(t.cnf.clauses); s.pre.append((r, t))
            lits = [v for d in s.dv[r + 1:] for v in d]
            t = ITotalizer(lits=lits, ubound=s.kmax, top_id=s.nv); s.nv = t.top_id
            s.solver.append_formula(t.cnf.clauses); s.suf.append((r + 1, t))
    def fix(s, r, val):
        bits = []
        for j, word in enumerate(s.states[r]):
            x = (val >> (s.w * (3 - j))) & ((1 << s.w) - 1)
            bits += [v if (x >> i) & 1 else -v for i, v in enumerate(word)]
        return bits
    def assumptions(s, k, fixes, matsui_edges=True):
        a = []
        for r, val in fixes: a += s.fix(r, val)
        if k < s.kmax: a.append(-s.tot.rhs[k])
        if hasattr(s, "pre"):
            for r, t in s.pre:  # rounds 0..r ; remaining R-1-r rounds
                m = k - Bj(s.n, s.R - 1 - r) if (matsui_edges or True) else k
                if 0 <= m < s.kmax: a.append(-t.rhs[m])
                if m < 0: a.append(-t.rhs[0]) if t.rhs else None
            for r, t in s.suf:  # rounds r..R-1 ; preceding r rounds
                m = k - Bj(s.n, r)
                if 0 <= m < s.kmax: a.append(-t.rhs[m])
        return a
    def solve(s, k, fixes=(), tlimit=None):
        """returns ('SAT', states) / ('UNSAT', None) / ('UNKNOWN', None). Nonzero input is required
        unless some fixed state is nonzero."""
        a = s.assumptions(k, fixes)
        if not any(v for _, v in fixes):
            sel = s.var(); s.solver.add_clause([-sel] + s.allbits); a.append(sel)
        timer = None
        if tlimit and not s.solver_name.startswith("cadical"):
            timer = threading.Timer(tlimit, s.solver.interrupt); timer.start()
        if timer is None: r = s.solver.solve(assumptions=a)
        else: r = s.solver.solve_limited(assumptions=a, expect_interrupt=True)
        if timer: timer.cancel(); s.solver.clear_interrupt()
        if r is None: return "UNKNOWN", None
        if not r: return "UNSAT", None
        m = set(x for x in s.solver.get_model() if x > 0)
        st = []
        for X in s.states:
            st.append(sum(sum(1 << i for i, v in enumerate(word) if v in m) << (s.w * (3 - j)) for j, word in enumerate(X)))
        return "SAT", st
    def minimize(s, fixes=(), lo=0, hi=None, tlimit=None, log=None):
        """Increase k from lo; first SAT is optimal if all below were UNSAT. Returns dict."""
        hi = s.kmax - 1 if hi is None else min(hi, s.kmax - 1)
        proven = True; unknown = []
        for k in range(lo, hi + 1):
            t0 = time.time()
            st, trail = s.solve(k, fixes, tlimit)
            if log: log(f"  k={k} {st} {time.time()-t0:.1f}s")
            if st == "SAT":
                return {"status": "SAT", "k": k, "optimal": proven, "unknown_k": unknown, "states": trail}
            if st == "UNKNOWN": proven = False; unknown.append(k)
        return {"status": "NONE_UP_TO", "k": hi, "optimal": proven, "unknown_k": unknown, "states": None}

def to_paper(n, states):
    """internal states -> (plaintext, round_outputs in paper convention)"""
    w = n // 4; m = (1 << w) - 1
    last = [(states[-1] >> (w * (3 - j))) & m for j in range(4)]
    outs = states[1:-1] + [(last[1] << 3 * w) | (last[0] << 2 * w) | (last[3] << w) | last[2]]
    return states[0], outs

def from_paper(n, pt, outs):
    w = n // 4; m = (1 << w) - 1
    y = [(outs[-1] >> (w * (3 - j))) & m for j in range(4)]
    return [pt] + list(outs[:-1]) + [(y[1] << 3 * w) | (y[0] << 2 * w) | (y[3] << w) | y[2]]

def check_states(n, states):
    pt, outs = to_paper(n, states)
    return check_trail.check(n, pt, outs)
