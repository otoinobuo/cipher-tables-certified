#!/usr/bin/env python3
"""Rotational-iterative characteristics: p-round trails with state_p = rotl(state_0, t) (same t on all four words).
For each t, minimal weight (bottom-up k, tlimit per k). Then unroll m periods and re-check the real weight of the
unrolled trail with check_trail (rotation does not preserve modadd weights exactly, so every unrolled copy is
re-checked; invalid unrolls are discarded). Output results/iter_<n>_p<p>.jsonl (states of the unrolled trails)."""
import sys, os, json, time, argparse
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import Model, Bj, check_states
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int); ap.add_argument("--p", type=int); ap.add_argument("--tlimit", type=float, default=120)
ap.add_argument("--slack", type=int, default=30); ap.add_argument("--ts", default=None)
a = ap.parse_args(); n, p = a.n, a.p; w = n // 4
def rotst(S, t):
    m = (1 << w) - 1; out = 0
    for j in range(4):
        x = (S >> (w * (3 - j))) & m; out |= (((x << t) | (x >> (w - t))) & m if t else x) << (w * (3 - j))
    return out
out = f"{RUN}/results/iter_{n}_p{p}.jsonl"
ts = [int(x) for x in a.ts.split(",")] if a.ts else list(range(w))
for t in ts:
    M = Model(n, p, kmax=Bj(n, p) + a.slack + 1, solver="glucose42")
    for j in range(4):
        A = M.states[0][j]; B = M.states[p][j]; RA = M.rot(A, t)
        for x, y in zip(RA, B): M.solver.add_clause([-x, y]); M.solver.add_clause([x, -y])
    t0 = time.time(); r = M.minimize(lo=Bj(n, p), tlimit=a.tlimit)
    rec = {"n": n, "p": p, "t": t, "status": r["status"], "k": r["k"], "optimal": r["optimal"], "unknown_k": r["unknown_k"], "secs": round(time.time() - t0, 1)}
    if r["states"]:
        base = r["states"]; rec["period_states"] = [hex(x) for x in base]
        unroll = {}
        st = list(base)
        for m in range(2, 12):
            st = st + [rotst(x, (t * (m - 1)) % w) for x in base[1:]]
            c = check_states(n, st)
            if not c["valid"]: break
            unroll[m] = {"weight": c["total"], "per_round": c["per_round"], "states": [hex(x) for x in st]}
        rec["unroll"] = unroll
    with open(out, "a") as f: f.write(json.dumps(rec) + "\n")
    print(json.dumps({k: (v if k != "unroll" else {m: u["weight"] for m, u in v.items()}) for k, v in rec.items() if k != "period_states"}), flush=True)
