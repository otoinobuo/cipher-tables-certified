"""Dump CLAASP's variable list, nv, nc and the SHA-256 of the clause body for one (N, R, k), using the same
ballet_run.build that cnfgen.build calls. usage: enccheck_dump_claasp.py N R k OUT.json"""
import sys, os, json, hashlib
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-recheck-20261115/scripts"))
import ballet_run
N, R, k, out = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
_, _, variables, dimacs = ballet_run.build(N, N, R, k)
lines = dimacs.strip().split("\n"); nv, nc = map(int, lines[0].split()[2:4]); body = lines[1:]
json.dump({"N": N, "R": R, "k": k, "nv": nv, "nc": nc, "variables": variables,
           "body_sha": hashlib.sha256(("\n".join(body) + "\n").encode()).hexdigest()}, open(out, "w"))
print(N, R, k, nv, nc)
