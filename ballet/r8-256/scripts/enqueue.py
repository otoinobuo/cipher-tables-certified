#!/usr/bin/env python3
"""Initial jobs for Ballet-256/256 8R weight <=37: lemmas L3..L7 (prio 000), then (W1,W8) cubes (prio 100).
Bounds used only to make the split finite (cases outside are separate roots, closed by the window clauses):
7-round window W2..W8 >= 26 => W1 <= 11; 6-round window W2..W7 >= 19 => W1+W8 <= 18."""
import os, json
Q = os.path.expanduser("~/exp_runs/ballet-r8-256-20261127/q/pending"); os.makedirs(Q, exist_ok=True)
B = {3: 2, 4: 6, 5: 10, 6: 19, 7: 26}
def put(j):
    json.dump(j, open(f"{Q}/{j['name']}.json", "w")); json.dump(j, open(f"{Q}/../roots/{j['name']}.json", "w"))
for r in (3, 4, 5, 6, 7):
    put({"name": f"000_L{r}", "kind": "lemma", "R": r, "k": B[r] - 1, "windows": False, "cons": [],
         "kto": 21600, "dto": 21600, "split": []})
cubes = [(f"c{a:02d}_{b:02d}", [[[1], a, a], [[8], b, b]]) for a in range(12) for b in range(12) if a + b <= 18]
cubes += [("x_w1ge12", [[[1], 12, None]]), ("x_w8ge12", [[[1], 0, 11], [[8], 12, None]]),
          ("x_sumge19", [[[1], 0, 11], [[8], 0, 11], [[1, 8], 19, None]])]
for n, c in cubes:
    put({"name": f"100_{n}", "kind": "cube", "R": 8, "k": 37, "windows": True, "cons": c,
         "kto": 2700, "dto": 10800, "split": [[2], [7], [4], [5], [3], [6]]})
print(len(cubes) + 5)
