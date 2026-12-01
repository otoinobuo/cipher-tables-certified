#!/usr/bin/env python3
"""Collect hub states (internal convention) from all upstream trails, with known prefix/suffix weights."""
import sys, os, json
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import from_paper, check_states
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
T = json.load(open(f"{RUN}/analysis/upstream_trails.json"))
OUTNAME = sys.argv[1] if len(sys.argv) > 1 else "hubs.json"
if OUTNAME != "hubs.json":  # round 2: also every saved result trail
    import glob
    for f in glob.glob(f"{RUN}/results/b*_R*_w*.json"):
        o = json.load(open(f)); T.append({"n": o["n"], "rounds": o["rounds"], "plaintext": o["plaintext"], "round_outputs": o["round_outputs"],
                                          "check": o["independent_check"], "file": os.path.basename(f)})
hubs = {}
for ti, t in enumerate(T):
    n = t["n"]; st = from_paper(n, int(t["plaintext"], 16), [int(x, 16) for x in t["round_outputs"]])
    c = check_states(n, st); assert c["valid"] and c["total"] == t["check"]["total"], (ti, c)
    pr = c["per_round"]; R = len(pr)
    for i, s in enumerate(st):
        h = hubs.setdefault((n, s), {"n": n, "state": hex(s), "pre": {}, "suf": {}, "src": []})
        a, b = sum(pr[:i]), sum(pr[i:])
        if i > 0 and (str(i) not in h["pre"] or h["pre"][str(i)] > a): h["pre"][str(i)] = a
        if i < R and (str(R - i) not in h["suf"] or h["suf"][str(R - i)] > b): h["suf"][str(R - i)] = b
        h["src"].append([ti, i])
H = list(hubs.values())
json.dump(H, open(f"{RUN}/analysis/{OUTNAME}", "w"), indent=0)
for n in (128, 256): print(n, sum(1 for h in H if h["n"] == n), "hubs")
