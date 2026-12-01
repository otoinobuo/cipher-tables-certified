#!/usr/bin/env python3
"""Extend a known trail (upstream index) by a rounds before and b rounds after: optimal fixed-end extensions."""
import sys, os, json, time
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import Model, Bj, check_states, from_paper
from save import save
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
T = json.load(open(f"{RUN}/analysis/upstream_trails.json"))
ti, a, b = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
t = T[ti]; n = t["n"]
st = from_paper(n, int(t["plaintext"], 16), [int(x, 16) for x in t["round_outputs"]])
c = check_states(n, st); full = list(st); tot = c["total"]
if a:
    M = Model(n, a, kmax=Bj(n, a) + 60, solver="glucose42")
    r = M.minimize(fixes=[(a, st[0])], lo=Bj(n, a), tlimit=120)
    print("prefix", a, r["status"], r["k"], r["optimal"]); full = r["states"][:-1] + full
if b:
    M = Model(n, b, kmax=Bj(n, b) + 60, solver="glucose42")
    r = M.minimize(fixes=[(0, st[-1])], lo=Bj(n, b), tlimit=120)
    print("suffix", b, r["status"], r["k"], r["optimal"])
    if r["states"] is None: sys.exit(0)
    full = full + r["states"][1:]
c2 = check_states(n, full)
print(f"base {n} R{t['rounds']} w{tot} -> R{len(full)-1} w{c2['total']} valid={c2['valid']} per={c2['per_round']}")
print(save(n, full, f"extend upstream trail [{ti}] {t['file'].split('/')[-1][:80]} by {a} rounds before / {b} after (optimal fixed-end SAT, glucose42)"))
