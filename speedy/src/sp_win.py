"""Lower bounds on active S-boxes for SPEEDY windows of m consecutive SB layers, start parity p (own code).
usage: sp_win.py "m:p,m:p,..." TIMEOUT OUTJSON.  K increases from max of sub-window bounds; UNSAT->K+1, SAT->record."""
import sys, os, json, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import speedy_cnf as S
JOBS = [tuple(int(y) for y in x.split(":")) for x in sys.argv[1].split(",")]
TO = int(sys.argv[2]); OUT = sys.argv[3]
KIS = os.path.expanduser("~/kissat/build/kissat")
B = json.load(open(OUT)) if os.path.exists(OUT) else {}
log = open(OUT + ".log", "a")
def P(*a): print(*a, file=log, flush=True)
def lb(m, p):
    if m == 1: return 1
    k = f"{m}:{p}"
    if k in B: return B[k]
    return None
for (m, p) in JOBS:
    key = f"{m}:{p}"
    if key in B: continue
    cands = [1]
    a = lb(m - 1, p); b = lb(m - 1, (p + 1) % 2)
    cands += [x for x in (a, b) if x is not None]
    K = max(cands)
    # windows inside: all verified sub-windows
    while True:
        win = []
        for st in range(m):
            for ln in range(2, m):
                if st + ln <= m:
                    v = lb(ln, (p + st) % 2)
                    if v: win.append((st, ln, v))
        c, meta = S.build(1, K, L=m, par=p, windows=win)
        fn = os.path.join(os.path.dirname(OUT), f"spwin_{os.getpid()}.cnf"); c.write(fn)
        t0 = time.time()
        try:
            r = subprocess.run(["nice", "-n", "17", KIS, "-q", fn], capture_output=True, text=True, timeout=TO); rc = r.returncode
        except subprocess.TimeoutExpired:
            rc = None
        dt = time.time() - t0
        if rc == 20:
            P(f"m={m} p={p} K={K} UNSAT {dt:.1f}s"); K += 1; continue
        if rc == 10:
            lits = [int(x) for l in r.stdout.splitlines() if l.startswith("v ") for x in l.split()[1:]]
            pos = set(x for x in lits if x > 0)
            acts = [sum(1 for i in range(32) if any(x in pos for x in meta["u"][k][i])) for k in range(m)]
            P(f"m={m} p={p} K={K} SAT {dt:.1f}s layer_actives={acts} sum={sum(acts)}")
            B[key] = K; json.dump(B, open(OUT, "w"), indent=1); break
        P(f"m={m} p={p} K={K} UNKNOWN rc={rc} {dt:.1f}s"); break
