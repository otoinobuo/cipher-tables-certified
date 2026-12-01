#!/usr/bin/env python3
"""Print round-input states of upstream trails; find repeated states (exact / common word-rotation)."""
import json, os, sys
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
T = json.load(open(f"{RUN}/analysis/upstream_trails.json"))
def split(x, n):
    w = n//4; m = (1<<w)-1
    return tuple((x >> (w*(3-i))) & m for i in range(4))
def rotw(s, t, w): return tuple(((v << t) | (v >> (w-t))) & ((1<<w)-1) for v in s)
def states(t):
    n = t["n"]; st = [split(int(t["plaintext"],16), n)]
    for o in t["round_outputs"][:-1]: st.append(split(int(o,16), n))
    return st  # round inputs 0..R-1
allst = {}
for ti, t in enumerate(T):
    n = t["n"]; w = n//4
    for i, s in enumerate(states(t)):
        allst.setdefault(n, []).append((s, ti, i))
want = sys.argv[1:] 
for ti, t in enumerate(T):
    if want and not any(x in t["file"] for x in want): continue
    n=t["n"]; w=n//4
    print(f"== [{ti}] {n} R{t['rounds']} w={t['check']['total']} {t['file'][-90:]}")
    for i, s in enumerate(states(t)):
        print(f"  r{i:2d} in " + " ".join(f"{v:0{w//4}x}" for v in s) + f"  w_r={t['check']['per_round'][i]}")
# canonical form under common rotation: map state -> list of occurrences
for n, L in allst.items():
    w = n//4; canon = {}
    for s, ti, i in L:
        c = min(rotw(s, r, w) for r in range(w))
        canon.setdefault(c, set()).add((ti, i, [r for r in range(w) if rotw(s, r, w)==c][0]))
    print(f"--- n={n}: states recurring within one trail (same trail, different rounds, up to common rotation)")
    for c, occ in canon.items():
        bytr = {}
        for ti, i, r in occ: bytr.setdefault(ti, []).append((i, r))
        for ti, lst in bytr.items():
            if len(lst) > 1: print(f"  trail[{ti}] R{T[ti]['rounds']} w{T[ti]['check']['total']}: rounds/rot {sorted(lst)}")
