#!/usr/bin/env python3
"""Splice closure over a pool of valid trails: for every state S occurring in pool trails, keep the best prefix
(trail of a rounds ending in S) and best suffix (b rounds starting in S); prefix+suffix at a common state is a
valid (a+b)-round trail (weights add: round weights depend only on the round's input/output differences).
Pool = upstream trails + every trail in results/*.json + hub segments in results/hub_*.jsonl.
Prints best per (n,R) and saves improvements over the published bound via save.save()."""
import sys, os, json, glob
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import check_states, from_paper
from save import save, PUB
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
RMAX = int(sys.argv[1]) if len(sys.argv) > 1 else 17
pool = []
for t in json.load(open(f"{RUN}/analysis/upstream_trails.json")):
    pool.append((t["n"], from_paper(t["n"], int(t["plaintext"], 16), [int(x, 16) for x in t["round_outputs"]])))
for f in glob.glob(f"{RUN}/results/b*_R*_w*.json"):
    o = json.load(open(f)); pool.append((o["n"], from_paper(o["n"], int(o["plaintext"], 16), [int(x, 16) for x in o["round_outputs"]])))
for f in glob.glob(f"{RUN}/results/hub_*.jsonl") + glob.glob(f"{RUN}/results/transplant_*.jsonl"):
    for l in open(f):
        o = json.loads(l)
        if o.get("states"): pool.append((o["n"], [int(x, 16) for x in o["states"]]))
best = {}
for n in (128, 256):
    pre, suf = {}, {}  # (S, len) -> (weight, states)
    def add(st):
        c = check_states(n, st)
        if not c["valid"]: return
        pr = c["per_round"]; R = len(pr)
        for i, S in enumerate(st):
            if i > 0:
                w = sum(pr[:i]); k = (S, i)
                if k not in pre or pre[k][0] > w: pre[k] = (w, st[:i + 1])
            if i < R:
                w = sum(pr[i:]); k = (S, R - i)
                if k not in suf or suf[k][0] > w: suf[k] = (w, st[i:])
    for nn, st in pool:
        if nn == n: add(st)
    changed = True; it = 0
    while changed and it < 6:
        changed = False; it += 1
        byS_pre, byS_suf = {}, {}
        for (S, a), v in pre.items(): byS_pre.setdefault(S, []).append((a, v))
        for (S, b), v in suf.items(): byS_suf.setdefault(S, []).append((b, v))
        cur = {}
        for S in byS_pre:
            if S not in byS_suf: continue
            for a, (wa, sa) in byS_pre[S]:
                for b, (wb, sb) in byS_suf[S]:
                    R = a + b
                    if R > RMAX: continue
                    if R not in cur or cur[R][0] > wa + wb: cur[R] = (wa + wb, sa + sb[1:])
        for R, (w, st) in cur.items():
            if (n, R) not in best or best[(n, R)][0] > w:
                best[(n, R)] = (w, st); add(st); changed = True
    for R in sorted(r for (m, r) in best if m == n):
        w, st = best[(n, R)]
        c = check_states(n, st); assert c["valid"] and c["total"] == w
        pb = PUB[n].get(R); flag = ""
        if pb is not None and w < pb:
            flag = f"  < published {pb}  saved {os.path.basename(save(n, st, 'splice closure (combine.py) over upstream trails + hub segments + earlier results')[0])}"
        elif pb is not None: flag = f"  (published {pb})"
        print(f"{n} R{R}: {w}{flag}")
