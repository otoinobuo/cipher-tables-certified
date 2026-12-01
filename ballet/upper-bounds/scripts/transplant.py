#!/usr/bin/env python3
"""Transplant 128-bit trails into Ballet-256 (each 32-bit word placed into a 64-bit word at shift s), as seeds.
Prints validity/weight of the embedded trail and of every maximal valid sub-run; valid runs are written to
results/transplant_256.jsonl so combine.py-style splicing / hub evaluation can use them."""
import sys, os, json, glob
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import check_states, from_paper
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
def emb(S, s):
    out = 0
    for j in range(4):
        x = (S >> (32 * (3 - j))) & 0xffffffff
        y = ((x << s) | (x >> (64 - s))) & (2**64 - 1) if s else x
        out |= y << (64 * (3 - j))
    return out
src = []
for f in glob.glob(f"{RUN}/results/b128_R1[2-6]_w*.json"):
    o = json.load(open(f)); src.append((o["weight"], o["rounds"], from_paper(128, int(o["plaintext"], 16), [int(x, 16) for x in o["round_outputs"]])))
src.sort(key=lambda x: (x[1], x[0]))
outf = open(f"{RUN}/results/transplant_256.jsonl", "w")
for w128, R, st in src:
    for s in range(64):
        e = [emb(S, s) for S in st]
        # longest valid runs
        best = None
        for i in range(R):
            for j in range(R, i, -1):
                c = check_states(256, e[i:j + 1])
                if c["valid"]:
                    if best is None or j - i > best[1] - best[0]: best = (i, j, c["total"])
                    outf.write(json.dumps({"n": 256, "states": [hex(x) for x in e[i:j + 1]], "weight": c["total"]}) + "\n")
                    break
        if best and best[1] - best[0] >= 12: print(f"128 R{R} w{w128} shift {s}: valid run rounds {best[0]}-{best[1]-1} ({best[1]-best[0]} rounds) weight {best[2]}")
