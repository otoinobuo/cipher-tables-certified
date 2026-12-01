#!/usr/bin/env python3
"""For the best trail per (n,R) in results/, describe which rounds are copied from which upstream trail
(maximal runs of identical consecutive states) and which rounds are new. Writes analysis/provenance.txt."""
import sys, os, json, glob
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import check_states, from_paper
from save import PUB
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
U = json.load(open(f"{RUN}/analysis/upstream_trails.json"))
ups = [(i, t["n"], t["rounds"], t["check"]["total"], from_paper(t["n"], int(t["plaintext"], 16), [int(x, 16) for x in t["round_outputs"]])) for i, t in enumerate(U)]
best = {}
for f in glob.glob(f"{RUN}/results/b*_R*_w*.json"):
    o = json.load(open(f)); k = (o["n"], o["rounds"])
    if k not in best or best[k][0] > o["weight"]: best[k] = (o["weight"], f, o)
lines = []
for (n, R), (w, f, o) in sorted(best.items()):
    st = from_paper(n, int(o["plaintext"], 16), [int(x, 16) for x in o["round_outputs"]])
    pr = check_states(n, st)["per_round"]
    # round r (states r -> r+1) is "copied" from upstream trail u at round q if st[r]==u[q] and st[r+1]==u[q+1]
    segs = []; r = 0
    while r < R:
        bestrun = (0, None, None)
        for (i, un, uR, uw, us) in ups:
            if un != n: continue
            for q in range(uR):
                L = 0
                while r + L < R and q + L < uR and st[r + L] == us[q + L] and st[r + L + 1] == us[q + L + 1]: L += 1
                if L > bestrun[0]: bestrun = (L, i, q)
        if bestrun[0] == 0:
            segs.append(f"r{r}:new({pr[r]})"); r += 1
        else:
            L, i, q = bestrun
            segs.append(f"r{r}-{r+L-1}:up[{i}] R{U[i]['rounds']}w{U[i]['check']['total']} rounds {q}-{q+L-1} ({sum(pr[r:r+L])})"); r += L
    lines.append(f"{n} R{R} w{w} (published {PUB[n].get(R)}) {os.path.basename(f)}\n    per_round {pr}\n    " + " | ".join(segs))
open(f"{RUN}/analysis/provenance.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(l for l in lines if "published None" not in l))
