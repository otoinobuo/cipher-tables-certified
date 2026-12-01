#!/usr/bin/env python3
"""Certificate status: every root (lemmas + 118 cubes) must be UNSAT_VERIFIED or SPLIT with all children closed.
Prints counts, open leaves, any FOUND_SAT/UNRESOLVED/CRASH."""
import os, json, glob
Q = os.path.expanduser("~/exp_runs/ballet-r8-256-20261127/q")
st, kids = {}, {}
for l in open(f"{Q}/results.tsv"):
    p = l.rstrip("\n").split("\t")
    if len(p) < 4: continue
    st[p[2]] = p[3]
    for x in p[4:]:
        if x.startswith("children="): kids[p[2]] = x[9:].split(",")
roots = sorted(os.path.basename(f)[:-5] for f in glob.glob(f"{Q}/roots/*.json"))
def closed(n):
    s = st.get(n)
    if s == "UNSAT_VERIFIED": return True
    if s == "SPLIT": return all(closed(c) for c in kids[n])
    return False
open_leaves = []
def walk(n):
    s = st.get(n)
    if s == "SPLIT":
        for c in kids[n]: walk(c)
    elif s != "UNSAT_VERIFIED": open_leaves.append((n, s or "pending/running"))
for r in roots: walk(r)
from collections import Counter
print("roots", len(roots), "closed", sum(closed(r) for r in roots))
print("results", dict(Counter(st.values())))
print("open leaves", len(open_leaves))
bad = [x for x in open_leaves if x[1] in ("FOUND_SAT", "UNRESOLVED", "CRASH")]
for x in bad: print("ATTENTION", *x)
print("ALL CLOSED (<=37 impossible (256/256 8R), modulo nothing: lemmas included)" if roots and all(closed(r) for r in roots) else "not yet")
