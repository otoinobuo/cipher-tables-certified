#!/usr/bin/env python3
"""Counter-encoding check for every verified SPEEDY-192 CNF (T1 = 4 rounds incl. region (a), T2, T3, the 2-round
instance, the window lemmas).

For each instance:
 (1) Tie to the file: the CNF is regenerated with the artifact's speedy_cnf.py from the arguments in its header line
     and must equal the published CNF clause for clause, with the same 'p cnf' line.
 (2) Completeness: every clause written by a counter (totalizer, Sinz sequential counter) or naming a counter output
     is checked under the intended meaning  o[t] <-> count(leaves) >= t+1  (totalizer)  and
     s[i][j] <-> count(x_0..x_i) >= j+1  (Sinz), the leaves being the act[k][i] variables (and, for the weight rule,
     the S-box class indicators y).  Clauses over at most two atoms are decided by an exact interval test, and, where
     the clipped enumeration has at most 20000 points, also by enumeration (both must agree).
 (3) A clause that is not valid under that meaning must be implied by one intended constraint read from the header
     (total actives <= K; each window >= its lemma value, whose value must equal the verified lemma table
     sp_win.json, and the derived bound rest <= K - lb; pairge; pattern; sums), or, for the weight rule, its
     forbidden region (N >= a, k2 >= b, k4 >= c, k6 >= d) must have minimum real weight
     3*max(a, b+c+d) + 2b + c + d*log2(4/3) >= 72 + 10*log2(4/3), decided exactly in rational arithmetic.
usage: enccheck_speedy.py SRCDIR BASE [--jobs n] [--limit n] [--mutant M] [--only REGEX]
mutants: tot_up (one upward totalizer clause claims one more), window_lb (one window bound +1 above the lemma),
         sinz (Sinz counter bound k-1), wlt (weight threshold 76.0)."""
import sys, os, re, gzip, json, importlib.util, math, multiprocessing as mp
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enccheck_core import Checker, justified
args = sys.argv[1:]
def opt(name, d=None):
    if name in args: i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return d
JOBS = int(opt("--jobs", "6")); LIMIT = int(opt("--limit", "0")); MUT = opt("--mutant"); ONLY = opt("--only")
SRC, BASE = args
SPWIN = json.load(open(f"{BASE}/runs/sp_win.json"))
sys.path.insert(0, SRC)
import cnfutil
spec = importlib.util.spec_from_file_location("speedy_cnf", f"{SRC}/speedy_cnf.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
assert SC.CNF is cnfutil.CNF
VALID = {}
ST = {}
orig_tot = cnfutil.CNF.totalizer; orig_seq = cnfutil.CNF.atmost_seq

if MUT == "tot_up":
    def orig_tot(self, xs):   # copy of CNF.totalizer with one downward clause shifted
        def rec(lst):
            if len(lst) == 1: return lst
            m = len(lst) // 2; a, b = rec(lst[:m]), rec(lst[m:])
            o = [self.new() for _ in range(len(a) + len(b))]
            for i in range(len(a) + 1):
                for j in range(len(b) + 1):
                    if i + j > 0:
                        c = [o[min(i + j - 1 + (1 if (i, j) == (1, 1) else 0), len(o) - 1)]]
                        if i: c.append(-a[i - 1])
                        if j: c.append(-b[j - 1])
                        self.add(c)
                    if i + j < len(o):
                        c = [-o[i + j]]
                        if i < len(a): c.append(a[i])
                        if j < len(b): c.append(b[j])
                        self.add(c)
            return o
        return rec(list(xs))
if MUT == "sinz":
    def orig_seq(self, xs, k): return cnfutil.CNF.__dict__["_real_seq"](self, xs, max(k - 1, 1))
    cnfutil.CNF._real_seq = cnfutil.CNF.atmost_seq

def w_tot(self, xs):
    ck = ST["ck"]; nv0 = self.nv; n0 = len(self.cl)
    o = orig_tot(self, xs)
    cnt = [nv0]
    def sim(lst):
        if len(lst) == 1:
            L, t = ck.leaf(lst[0]); assert t == 0 and len(L) == 1 and lst[0] not in ST["aux"]
            return [lst[0]], L
        m = len(lst) // 2; a, La = sim(lst[:m]); b, Lb = sim(lst[m:])
        assert La.isdisjoint(Lb); L = La | Lb
        oo = list(range(cnt[0] + 1, cnt[0] + len(a) + len(b) + 1)); cnt[0] += len(oo)
        for t, x in enumerate(oo): ck.sem[x] = (L, t); ST["aux"].add(x)
        return oo, L
    oo, L = sim(list(xs))
    assert oo == o and cnt[0] == self.nv, "totalizer variable layout"
    ST["ranges"].append((n0, len(self.cl))); ST["tots"].append((L, o))
    return o
def w_seq(self, xs, k):
    ck = ST["ck"]; nv0 = self.nv; n0 = len(self.cl)
    orig_seq(self, xs, k)
    n = len(xs)
    for x in xs: ck.leaf(x)
    if self.nv > nv0:
        kk = (self.nv - nv0) // (n - 1); assert kk * (n - 1) == self.nv - nv0
        v = nv0
        for i in range(n - 1):
            P = frozenset(xs[:i + 1])
            for j in range(kk): v += 1; ck.sem[v] = (P, j); ST["aux"].add(v)
    else: assert self.nv == nv0
    ST["ranges"].append((n0, len(self.cl)))
cnfutil.CNF.totalizer = w_tot; cnfutil.CNF.atmost_seq = w_seq

def parse(header):
    m = re.match(r"c \S*speedy_cnf\.py (.*)$", header); assert m, header
    a = {}
    for piece in re.split(r" (?=--[A-Za-z])", m.group(1)):
        piece = piece[2:]
        if "=" in piece.split(" ", 1)[0]: k, v = piece.split("=", 1)
        else: k, _, v = piece.partition(" ")
        a[k] = v
    return a

def weight_ok(N, b, c, d):
    """3N + 2b + c + d*log2(4/3) >= 72 + 10*log2(4/3), exactly: with A = 3N+2b+c-72, e = 10-d: 2^A * 3^e >= 4^e."""
    A = 3 * N + 2 * b + c - 72; e = 10 - d
    return Fraction(2) ** A * Fraction(3) ** e >= Fraction(4) ** e

def one(item):
    name, path = item
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        header = f.readline().rstrip("\n"); lines = [l.rstrip("\n") for l in f]
    res = {"name": name, "problems": [], "counter_clauses": 0, "valid": 0, "constraints": 0, "agree": 0}
    P = res["problems"]
    a = parse(header)
    R = int(a["R"]); K = int(a["K"]) if a.get("K") else None
    wlt = float(a["wlt"]) if a.get("wlt") else None
    if MUT == "wlt" and wlt: wlt = 76.0
    pat = None
    if a.get("pattern"): pat = [None if x == "-" else (("ge", int(x[:-1])) if x.endswith("+") else int(x)) for x in a["pattern"].split(",")]
    win = json.loads(a["windows"]) if a.get("windows") else None
    if MUT == "window_lb" and win: win = [list(w) for w in win]; win[0][2] += 1
    sums = json.loads(a["sums"]) if a.get("sums") else None
    pairge = [int(x) for x in a.get("pairge", "").split()] if a.get("pairge") else []
    L = int(a["L"]) if a.get("L") else None; par = int(a.get("par", "0") or 0)
    ck = Checker(); ck.valid_cache = VALID
    ST.update(ck=ck, ranges=[], tots=[], aux=set())
    c, meta = SC.build(R, K, pairge, wlt, pattern=pat, L=L, par=par, windows=win, sums=sums)
    # (1) file equality
    gen = [f"p cnf {c.nv} {len(c.cl)}"] + [" ".join(map(str, x)) + " 0" for x in c.cl]
    if gen != lines: P.append(f"CNF differs from regeneration ({len(lines)} vs {len(gen)} lines)")
    # intended constraints
    LL = meta["L"]; act = meta["act"]
    lay = lambda ks: frozenset(x for k in ks for x in act[k])
    allact = lay(range(LL))
    intended = []
    if K is not None: intended.append((allact, None, K))
    for st, ln, lb in (win or []):
        key = f"{ln}:{(par + st) % 2}"
        if SPWIN.get(key) != lb: P.append(f"window {st},{ln} bound {lb} != verified lemma {key}={SPWIN.get(key)}")
        W = lay(range(st, st + ln)); intended.append((W, lb, None))
        if K is not None: intended.append((allact - W, None, K - lb))
    for p in pairge: intended.append((lay([2 * p - 1, 2 * p]), 15, None))
    for k, n in enumerate(pat or []):
        if n is None: continue
        intended.append((lay([k]), n[1], None) if isinstance(n, tuple) else (lay([k]), n or None, n))
    for lays, lo, hi in (sums or []): intended.append((lay(lays), lo or None, hi))
    # weight-rule sets
    wsets = {}
    if wlt is not None:
        (LN, _), (L2, _), (L4, _), (L6, _) = ST["tots"][-4:]
        assert LN == allact and all(len(x) == 32 * LL and x.isdisjoint(allact) for x in (L2, L4, L6))
        assert L2.isdisjoint(L4) and L2.isdisjoint(L6) and L4.isdisjoint(L6)
        wsets = {id(LN): "N", id(L2): 2, id(L4): 4, id(L6): 6}
    inr = set()
    for s, e in ST["ranges"]: inr.update(range(s, e))
    aux = ST["aux"]
    for i, cl in enumerate(c.cl):
        if i not in inr and not any(abs(l) in aux for l in cl): continue
        res["counter_clauses"] += 1
        if wsets and i not in inr and all(l < 0 for l in cl) and all(id(ck.sem[-l][0]) in wsets for l in cl):
            bd = {"N": 0, 2: 0, 4: 0, 6: 0}
            for l in cl: Ls, t = ck.sem[-l]; bd[wsets[id(Ls)]] = max(bd[wsets[id(Ls)]], t + 1)
            N = max(bd["N"], bd[2] + bd[4] + bd[6])
            res["constraints"] += 1
            if not weight_ok(N, bd[2], bd[4], bd[6]): P.append(f"weight clause forbids weight < w*: {bd}")
            continue
        r = ck.check_clause(cl)
        if r[0] == "valid": res["valid"] += 1; continue
        res["constraints"] += 1
        if not justified(r, intended): P.append(f"unjustified clause {cl[:4]} {r[0]} {r[2:] if len(r) > 2 else ''}")
    res["agree"] = ck.agree
    return res

if __name__ == "__main__":
    items = []
    for l in open(f"{BASE}/q/results.tsv"):
        p = l.rstrip("\n").split("\t")
        if len(p) > 3 and p[3] == "UNSAT_VERIFIED" and (p[1] in ("T1", "T2", "T3") or p[2] == "TEST_r2k12"):
            items.append((p[2], f"{BASE}/qruns/{p[2]}.cnf.gz"))
    for n in ["sp4_p3_x8_0", "sp4_p3_x8_1", "sp4_p3_x8_2", "sp4_p3_x8_3", "sp4_p3_x8_4", "sp4_p3_x8_5", "sp4_p3_x8_6p",
              "sp4_p1_k33_b", "sp4_p2_k33_a", "lemma_2_0", "lemma_2_1", "lemma_3_0", "lemma_3_1", "lemma_4_0"]:
        items.append((n, f"{BASE}/runs/{n}.cnf"))
    if ONLY: items = [x for x in items if re.search(ONLY, x[0])]
    if LIMIT: items = items[:LIMIT]
    bad = n = 0; tot = {"counter_clauses": 0, "valid": 0, "constraints": 0, "agree": 0}; groups = {}
    with mp.Pool(JOBS) as pool:
        for r in pool.imap_unordered(one, items):
            n += 1
            for kk in tot: tot[kk] += r[kk]
            g = re.match(r"(T\d|TEST|sp4|lemma)", r["name"]).group(1); groups[g] = groups.get(g, 0) + 1
            if r["problems"]:
                bad += 1
                if bad <= 20: print("FAIL", r["name"], "; ".join(r["problems"][:3]), flush=True)
    print(f"SPEEDY{' mutant=' + MUT if MUT else ''}: instances {n} {dict(sorted(groups.items()))}, counter clauses "
          f"{tot['counter_clauses']} (valid {tot['valid']}, constraints {tot['constraints']}; interval test and "
          f"enumeration agreed on {tot['agree']}), failing instances {bad} -> " + ("OK" if bad == 0 and n == len(items) and n else "PROBLEMS"))
    sys.exit(0 if bad == 0 and n else 1)
