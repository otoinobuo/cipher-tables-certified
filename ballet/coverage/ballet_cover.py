#!/usr/bin/env python3
"""Coverage check for the Ballet 8-round lower bounds, derived only from the header line of each verified CNF
(qruns/<name>.cnf.gz, written by cnfgen.build from the same arguments as the clauses).
Header: "c ballet-N/N R=8 k<=K windows=True cons=[[rounds, lo, hi], ...] job=NAME".
Checks: (1) the verified rows of results.tsv are exactly the CNFs on disk; (2) the five window lemmas are the
R-round instances with k = B_R - 1 and no extra constraints; (3) all cube leaves are R=8, k<=K with window clauses;
(4) the cube leaves cover every (W_1..W_8) in N^8, conservatively treating each round set as an independent
coordinate (cut at all interval ends; every elementary segment must be covered).
Usage: ballet_cover.py RUNDIR K"""
import sys, re, ast, gzip, glob, os
D, K = sys.argv[1], int(sys.argv[2])
INF = 10**9
def hi_(v): return INF if v is None else v
def feasible(box):
    """False if the box is empty over the integers because a set constraint contradicts the ranges of its
    single-element members (sum of member ranges disjoint from the set range). Otherwise True (conservative)."""
    for k, (lo, hi) in box.items():
        if len(k) < 2: continue
        mlo = mhi = 0
        for e in k:
            if (e,) in box: a, b = box[(e,)]; mlo += a; mhi = INF if (b is None or mhi >= INF) else mhi + b
            else: mhi = INF
        if mlo > hi_(hi) or mhi < lo: return False
    return True
def covers(leaves):
    """leaves: list of dict key->(lo,hi). Return list of uncovered partial boxes (empty = covered)."""
    if any(not l for l in leaves): return []
    if not leaves: return [{}]
    keys = sorted({k for l in leaves for k in l}, key=lambda k: (-sum(k in l for l in leaves), k))
    k = keys[0]
    cuts = {0}
    for l in leaves:
        if k in l:
            lo, hi = l[k]; cuts.add(lo)
            if hi is not None: cuts.add(hi + 1)
    cuts = sorted(cuts); segs = [(c, (cuts[i+1] - 1) if i + 1 < len(cuts) else None) for i, c in enumerate(cuts)]
    gaps = []
    for a, b in segs:
        sub = []
        for l in leaves:
            if k not in l: sub.append(l); continue
            lo, hi = l[k]
            if lo <= a and hi_(b) <= hi_(hi):
                sub.append({kk: v for kk, v in l.items() if kk != k})
        for g in covers(sub): g = dict(g); g[k] = (a, b); gaps.append(g)
    return gaps

ver = {l.split("\t")[2] for l in open(f"{D}/q/results.tsv") if l.split("\t")[3] == "UNSAT_VERIFIED"}
files = {os.path.basename(f)[:-7]: f for f in glob.glob(f"{D}/qruns/*.cnf.gz")}
ok = set(files) == ver
print("verified rows", len(ver), "CNFs", len(files), "same set:", ok)
B = {3: 2, 4: 6, 5: 10, 6: 19, 7: 26}; lem = {}; leaves = []
for n, f in sorted(files.items()):
    h = gzip.open(f, "rt").readline()
    m = re.match(r"c ballet-(\d+)/\d+ R=(\d+) k<=(\d+) windows=(True|False) cons=(.*) job=(\S+)$", h.strip())
    assert m and m.group(6) == n, (n, h)
    R, k, win, cons = int(m.group(2)), int(m.group(3)), m.group(4) == "True", ast.literal_eval(m.group(5))
    if not win: lem[R] = (k, cons)
    else:
        if (R, k) != (8, K): print("bad leaf", n, R, k); ok = False
        leaves.append({tuple(r): (lo, hi) for r, lo, hi in cons})
lok = lem == {r: (B[r] - 1, []) for r in B}
print("window lemmas L3..L7 with k = B-1, no constraints:", lok); ok &= lok
gaps = [g for g in covers(leaves) if feasible(g)]
print("cube leaves", len(leaves), "uncovered boxes", len(gaps)); ok &= not gaps
for g in gaps[:10]: print("   gap:", g)
print("ALL COVERED" if ok else "PROBLEMS"); sys.exit(0 if ok else 1)
