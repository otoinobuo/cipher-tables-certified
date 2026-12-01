#!/usr/bin/env python3
"""Large-neighbourhood re-optimisation of a trail: fix the states at both ends of a window of L rounds
(junctions only; an end window leaves its outer end free), and ask SAT for a lighter interior (top-down:
k = current-1, then lower while SAT). Accept improvements, repeat until a full sweep finds none.
Start trail = best saved/upstream trail for (n,R) (or --start file). Saves every improvement via save.save()."""
import sys, os, json, glob, time, argparse
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import Model, Bj, check_states, from_paper
from save import save
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int); ap.add_argument("--R", type=int)
ap.add_argument("--L", default="3,4,5,6,7"); ap.add_argument("--tlimit", type=float, default=300)
ap.add_argument("--start", default=None); ap.add_argument("--rank", type=int, default=0)
a = ap.parse_args(); n, R = a.n, a.R
def pool():
    out = []
    for f in glob.glob(f"{RUN}/results/b{n}_R{R}_w*.json"):
        o = json.load(open(f)); out.append(from_paper(n, int(o["plaintext"], 16), [int(x, 16) for x in o["round_outputs"]]))
    for t in json.load(open(f"{RUN}/analysis/upstream_trails.json")):
        if t["n"] == n and t["rounds"] == R:
            out.append(from_paper(n, int(t["plaintext"], 16), [int(x, 16) for x in t["round_outputs"]]))
    out.sort(key=lambda st: check_states(n, st)["total"]); return out
if a.start:
    o = json.load(open(a.start)); st = from_paper(n, int(o["plaintext"], 16), [int(x, 16) for x in o["round_outputs"]])
else:
    st = pool()[a.rank]
models = {}
def M(L):
    if L not in models: models[L] = Model(n, L, kmax=Bj(n, L) + 70, solver="glucose42")
    return models[L]
Ls = [int(x) for x in a.L.split(",")]
cur = check_states(n, st); print(f"start {n} R{R} w{cur['total']} {cur['per_round']}", flush=True)
improved = True
while improved:
    improved = False
    for L in Ls:
        if L > R: continue
        for i in range(0, R - L + 1):
            pr = check_states(n, st)["per_round"]; inner = sum(pr[i:i + L])
            fixes = []
            if i > 0: fixes.append((0, st[i]))
            if i + L < R: fixes.append((L, st[i + L]))
            if not fixes: continue
            m = M(L); k = inner - 1; bestseg = None; t0 = time.time()
            while k >= Bj(n, L):
                s, seg = m.solve(k, fixes, a.tlimit)
                if s != "SAT": break
                w = check_states(n, seg)["total"]; bestseg = seg; k = w - 1
            if bestseg:
                new = st[:i] + bestseg + st[i + L + 1:]
                c = check_states(n, new); assert c["valid"]
                if c["total"] < check_states(n, st)["total"]:
                    st = new; improved = True
                    p = save(n, st, f"LNS window re-optimisation (lns.py, L={L}, i={i})")
                    print(f"  L={L} i={i}: {inner} -> {sum(c['per_round'][i:i+L])}  total {c['total']}  {os.path.basename(p[0])}", flush=True)
            print(f"  L={L} i={i} done {time.time()-t0:.1f}s (last k tried {k}, status {s})", flush=True)
c = check_states(n, st); print(f"final {n} R{R} w{c['total']} {c['per_round']}", flush=True)
