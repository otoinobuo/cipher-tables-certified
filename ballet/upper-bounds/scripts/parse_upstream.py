#!/usr/bin/env python3
"""Extract every single-key XOR differential trail in the upstream repo into a common JSON
(n, rounds, plaintext, round_outputs, claimed total) and re-check with check_trail."""
import sys, os, re, json, glob, ast
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
OLD = os.path.expanduser("~/exp_runs/ballet-recheck-20261115")
sys.path.insert(0, f"{OLD}/scripts"); import check_trail
UP = f"{OLD}/upstream/claasping_ballet/Ballet/results"
def load(path):
    s = open(path).read()
    try: return json.loads(s)
    except Exception: pass
    s = re.sub(r"'cipher': (ballet_[a-z0-9_]+)", r"'cipher': '\1'", s)
    i = s.index("{"); depth = 0
    for j in range(i, len(s)):
        if s[j] == "{": depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0: return ast.literal_eval(s[i:j+1])
out = []
for d in ["findDifferentialTrailViaSplicing", "findLowerDifferentialTrail", "findLowestDifferentialTrail"]:
    for p in sorted(glob.glob(f"{UP}/*/{d}/*")):
        if "linear" in os.path.basename(p) and "differential_linear" not in os.path.basename(p): pass
        try: o = load(p)
        except Exception as e: print("FAIL", p, e); continue
        if not o or o.get("model_type") != "xor_differential": continue
        m = re.match(r"ballet_p(\d+)_k(\d+)_o\d+_r(\d+)", o["cipher"])
        n, key, R = map(int, m.groups())
        if key != n: continue
        cv = o["components_values"]
        h = lambda s: int(s, 16)
        outs = [h(cv[f"intermediate_output_{i}_10"]["value"]) for i in range(R-1)] + [h(cv[f"cipher_output_{R-1}_10"]["value"])]
        pt = h(cv["plaintext"]["value"])
        chk = check_trail.check(n, pt, outs)
        out.append({"file": os.path.relpath(p, UP), "n": n, "rounds": R, "claimed": o.get("total_weight"),
                    "plaintext": hex(pt), "round_outputs": [hex(x) for x in outs], "check": chk})
json.dump(out, open(f"{RUN}/analysis/upstream_trails.json", "w"), indent=1)
for t in sorted(out, key=lambda t: (t["n"], t["rounds"], t["check"]["total"])):
    print(t["n"], t["rounds"], t["claimed"], t["check"]["total"], t["check"]["valid"], t["check"]["per_round"], os.path.basename(t["file"])[:60])
