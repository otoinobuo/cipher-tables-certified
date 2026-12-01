#!/usr/bin/env python3
"""For hub states S: Q_e(S) = min weight of an e-round trail starting at S (dir=fwd),
P_e(S) = min weight of an e-round trail ending at S (dir=bwd). Incremental pysat, one model per (n,e,dir).
Output: results/hub_<n>_<dir><e>.jsonl (one line per hub; status optimal/upper/unknown)."""
import sys, os, json, time, argparse
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import Model, Bj, check_states
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int); ap.add_argument("--e", type=int); ap.add_argument("--dir", choices=["fwd", "bwd"])
ap.add_argument("--tlimit", type=float, default=60); ap.add_argument("--solver", default="glucose42"); ap.add_argument("--slack", type=int, default=45)
ap.add_argument("--maxhw", type=int, default=999); ap.add_argument("--hubs", default=f"{RUN}/analysis/hubs.json"); ap.add_argument("--out", default=None)
a = ap.parse_args()
H = [h for h in json.load(open(a.hubs)) if h["n"] == a.n and bin(int(h["state"], 16)).count("1") <= a.maxhw]
H.sort(key=lambda h: bin(int(h["state"], 16)).count("1"))
out = a.out or f"{RUN}/results/hub_{a.n}_{a.dir}{a.e}.jsonl"
done = set()
if os.path.exists(out):
    for l in open(out): done.add(json.loads(l)["state"])
known_key = "suf" if a.dir == "fwd" else "pre"
M = Model(a.n, a.e, kmax=Bj(a.n, a.e) + a.slack + 1, solver=a.solver)
for h in H:
    if h["state"] in done: continue
    S = int(h["state"], 16); t0 = time.time()
    if S == 0: continue
    kn = h[known_key].get(str(a.e))
    hi = kn if kn is not None else Bj(a.n, a.e) + a.slack
    fixes = [(0, S)] if a.dir == "fwd" else [(a.e, S)]
    r = M.minimize(fixes=fixes, lo=Bj(a.n, a.e), hi=hi, tlimit=a.tlimit)
    rec = {"state": h["state"], "n": a.n, "dir": a.dir, "e": a.e, "known": kn, "status": r["status"], "k": r["k"],
           "optimal": r["optimal"], "unknown_k": r["unknown_k"], "secs": round(time.time() - t0, 1)}
    if r["states"]:
        c = check_states(a.n, r["states"]); rec["check"] = c; rec["states"] = [hex(x) for x in r["states"]]
        assert c["valid"] and c["total"] <= r["k"], c
    with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
    print(json.dumps({k: v for k, v in rec.items() if k not in ("states", "check")}), flush=True)
