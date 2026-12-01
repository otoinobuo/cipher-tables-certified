#!/usr/bin/env python3
"""Initial jobs: lemmas L3..L7 (prio 000), then the 118 (W1,W8) cubes (prio 100)."""
import os, json
Q = os.path.expanduser("~/exp_runs/ballet-r8-128-20261123/q/pending"); os.makedirs(Q, exist_ok=True)
B = {3: 2, 4: 6, 5: 10, 6: 19, 7: 26}
def put(j):
    json.dump(j, open(f"{Q}/{j['name']}.json", "w")); json.dump(j, open(f"{Q}/../roots/{j['name']}.json", "w"))
for r in (3, 4, 5, 6, 7):
    put({"name": f"000_L{r}", "kind": "lemma", "R": r, "k": B[r] - 1, "windows": False, "cons": [],
         "kto": 21600, "dto": 21600, "split": []})
cubes = [(f"c{a:02d}_{b:02d}", [[[1], a, a], [[8], b, b]]) for a in range(11) for b in range(11) if a + b <= 17]
cubes += [("x_w1ge11", [[[1], 11, None]]), ("x_w8ge11", [[[1], 0, 10], [[8], 11, None]]),
          ("x_sumge18", [[[1], 0, 10], [[8], 0, 10], [[1, 8], 18, None]])]
for n, c in cubes:
    put({"name": f"100_{n}", "kind": "cube", "R": 8, "k": 36, "windows": True, "cons": c,
         "kto": 2700, "dto": 10800, "split": [[2], [7], [4], [5], [3], [6]]})
print(len(cubes) + 5)
