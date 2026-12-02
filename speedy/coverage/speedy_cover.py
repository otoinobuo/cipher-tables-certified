#!/usr/bin/env python3
"""Coverage check for the SPEEDY-192 lower bounds, derived only from the header line of each verified leaf CNF.
Each header records the generator arguments (--sums, --pattern, --pairge) from which the CNF clauses were made.
A leaf is a box: for some layer sets S, lo <= sum_{k in S} x_k <= hi (x_k = active S-boxes in layer k, 0-based).
Coverage is checked conservatively: every layer set is treated as an independent coordinate, the axis of each
coordinate is cut at all interval ends, and every elementary segment must be covered by some leaf. Points with
x_0 = 0 are excluded by the unit clause act[0][0] that the generator writes into every CNF (sym=True); that each CNF is exactly the generator output for its header is checked by speedy/model-check/enccheck_speedy.py.
Usage: speedy_cover.py BASE   (prints one line per bound and exits non-zero on any gap)."""
import sys, os, re, gzip, json, glob
BASE = sys.argv[1]
def header(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f: return f.readline()
def leaf_from_header(h):
    box = {}
    m = re.search(r"--sums (\[.*?\]\])(?= --)", h)
    if m:
        for lays, lo, hi in json.loads(m.group(1)): box[tuple(lays)] = (lo or 0, hi)
    m = re.search(r"--pattern=(\S+)", h)
    if m:
        for k, t in enumerate(m.group(1).split(",")):
            if t == "-": continue
            box[(k,)] = (int(t[:-1]), None) if t.endswith("+") else (int(t), int(t))
    m = re.search(r"--pairge((?: \d+)+)", h)
    if m:
        for p in map(int, m.group(1).split()): box[(2*p-1, 2*p)] = (15, None)
    R = int(re.search(r"--R (\d+)", h).group(1)); K = int(re.search(r"--K (\d+)", h).group(1))
    w = re.search(r"--wlt (\S+)", h)
    return R, K, (w.group(1) if w else None), box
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
def verified_rows(path, task):
    out = []
    for l in open(path):
        p = l.rstrip("\n").split("\t")
        if len(p) > 3 and p[1] == task and p[3] == "UNSAT_VERIFIED": out.append(p[2])
    return out
ok = True
def run(title, files, R0, K0, wlt0):
    global ok
    leaves = []; bad = []
    for f in files:
        h = header(f)
        R, K, w, box = leaf_from_header(h)
        if (R, K, w) != (R0, K0, wlt0): bad.append((f, R, K, w))
        leaves.append(box)
    leaves.append({(0,): (0, 0)})   # x_0 = 0 excluded by the unit clause act[0][0]
    gaps = [g for g in covers(leaves) if feasible(g)]
    good = not bad and not gaps; ok &= good
    print(f"{title}: leaves {len(files)}, header mismatches {len(bad)}, uncovered boxes {len(gaps)} -> {'COVERED' if good else 'GAP'}")
    for g in gaps[:10]: print("   gap:", g)
    for b in bad[:5]: print("   mismatch:", b)
q = f"{BASE}/q/results.tsv"
t1 = [f"{BASE}/qruns/{n}.cnf.gz" for n in verified_rows(q, "T1")]
rega = []
for line in open(f"{BASE}/logs/p3split.tsv"):
    if "drat_verified=1" in line: rega.append(f"{BASE}/runs/{line.split()[0]}.cnf")
rega += [f"{BASE}/runs/sp4_p1_k33_b.cnf", f"{BASE}/runs/sp4_p2_k33_a.cnf"]
for f in rega:
    n = os.path.basename(f)[:-4]
    v = open(f"{BASE}/logs/{n}.drattrim").read().count("s VERIFIED")
    print(f"   region (a) piece {n}: drat-trim VERIFIED={v}"); ok &= v == 1
run("SPEEDY-192 4 rounds, <=33 active", t1 + rega, 4, 33, None)
run("SPEEDY-192 3 rounds, <=22 active", [f"{BASE}/qruns/{n}.cnf.gz" for n in verified_rows(q, "T2")], 3, 22, None)
run("SPEEDY-192 3 rounds, weight < 76.1503749", [f"{BASE}/qruns/{n}.cnf.gz" for n in verified_rows(q, "T3")], 3, 25, "76.1503749")
for f in t1[:3] + rega[:2]:
    pass
print("ALL COVERED" if ok else "PROBLEMS")
sys.exit(0 if ok else 1)
