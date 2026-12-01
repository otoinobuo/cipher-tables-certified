"""Bit-level SAT model of SPEEDY-r-192 differential characteristics (own code).
Layers: for each round: SB (layer 2r), SC, SB (layer 2r+1), SC, MC.  Active S-boxes counted in all 2R SB layers.
Usage: python3 -I speedy_cnf.py --R 4 --K 33 [--pairge 1] [--wlt 76.1503] --out x.cnf
--pairge p : require x_{2p}+x_{2p+1} >= 15 (paper's 1-based layer numbering, p=1..R-1), i.e. the region the
             paper's pruning (x_i+x_{i+1}<=14, i even) excluded.
"""
import argparse, json, math, os, sys, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cnfutil import CNF, minimize_forbidden
from speedy import DDT

HERE = os.path.dirname(os.path.abspath(__file__))


def ddt_cubes():
    cache = os.path.join(HERE, "ddt_cubes.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    # point encoding: bits 0..5 = input diff (bit b = 2^b of value), bits 6..11 = output diff
    allowed = [a | (b << 6) for a in range(64) for b in range(64) if DDT[a][b] > 0]
    cubes = minimize_forbidden(12, allowed, tries=6)
    cls = {}
    for val in (2, 4, 6):
        pts = [a | (b << 6) for a in range(1, 64) for b in range(64) if DDT[a][b] == val]
        # cubes covering exactly points whose DDT==val (complement: anything else)
        cls[val] = minimize_forbidden(12, [p for p in range(4096) if p not in set(pts)], tries=4)
    res = (cubes, cls)
    pickle.dump(res, open(cache, "wb"))
    return res


def build(R, K=None, pairge=(), wlt=None, sym=True, pattern=None, fix_layer_max=None, L=None, par=0, windows=None, sums=None):
    """L layers (default 2R); par=1 means layer 0 is the SECOND SB of a round (followed by SC,MC).
    windows: list of (start, length, lb) verified lower bounds -> sum over other layers <= K - lb."""
    c = CNF()
    cubes, wcls = ddt_cubes()
    if L is None:
        L = 2 * R
    u = [[[None] * 6 for _ in range(32)] for _ in range(L)]
    v = [[[c.new() for _ in range(6)] for _ in range(32)] for _ in range(L)]
    act = [[c.new() for _ in range(32)] for _ in range(L)]
    # layer 0 input fresh
    u[0] = [[c.new() for _ in range(6)] for _ in range(32)]
    for k in range(L - 1):
        sc = [[v[k][(i + j) % 32][j] for j in range(6)] for i in range(32)]
        if (k + par) % 2 == 0:
            u[k + 1] = sc
        else:
            nu = [[c.new() for _ in range(6)] for _ in range(32)]
            for i in range(32):
                for j in range(6):
                    c.xor_eq([sc[(i + a) % 32][j] for a in (0, 1, 5, 9, 15, 21, 26)], nu[i][j], 0)
            u[k + 1] = nu
    wv = {2: [], 4: [], 6: []}
    for k in range(L):
        for i in range(32):
            # bit b of value = column (5-b)
            bitvar = [u[k][i][5 - b] for b in range(6)] + [v[k][i][5 - b] for b in range(6)]
            for cube in cubes:
                c.add([(-bitvar[b] if val else bitvar[b]) for b, val in cube.items()])
            c.or_def(act[k][i], [u[k][i][j] for j in range(6)])
            for j in range(6):
                c.add([act[k][i], -v[k][i][j]])
            if wlt is not None:
                for val in (2, 4, 6):
                    y = c.new()
                    wv[val].append(y)
                    for cube in wcls[val]:
                        c.add([(-bitvar[b] if bv else bitvar[b]) for b, bv in cube.items()] + [y])
    allact = [a for k in range(L) for a in act[k]]
    if sym:
        c.add([act[0][0]])
    else:
        c.add(allact[:32])
    if K is not None:
        if wlt is None:
            c.atmost_seq(allact, K)
        for (st, ln, lb) in (windows or []):
            rest = [a for k in range(L) if not (st <= k < st + ln) for a in act[k]]
            if rest and K - lb < len(rest):
                if K - lb < 0:
                    c.add([])
                else:
                    c.atmost_seq(rest, K - lb)
    for p in pairge:
        o = c.totalizer(act[2 * p - 1] + act[2 * p])
        c.add([o[14]])
    if pattern is not None:
        for k, n in enumerate(pattern):
            if n is None:
                continue
            o = c.totalizer(act[k])
            if isinstance(n, tuple):
                c.add([o[n[1] - 1]])
                continue
            if n > 0:
                c.add([o[n - 1]])
            if n < 32:
                c.add([-o[n]])
    for (lays, lo, hi) in (sums or []):
        o = c.totalizer([a for k in lays for a in act[k]])
        if lo is not None and lo > 0:
            c.add([o[lo - 1]])
        if hi is not None and hi < len(o):
            c.add([-o[hi]])
    if fix_layer_max is not None:
        for k, n in fix_layer_max.items():
            c.atmost_seq(act[k], n)
    if wlt is not None:
        # sum 3*act + 2*c2 + 1*c4 + log2(8/6)*c6 < wlt
        w6 = -math.log2(6 / 64) - 3
        nmax = int(math.floor((wlt - 1e-9) / 3))
        if K is not None:
            nmax = min(nmax, K)
        NA = c.totalizer(allact)
        c.add([-NA[nmax]])  # at most nmax actives
        T2, T4, T6 = (c.totalizer(wv[2]), c.totalizer(wv[4]), c.totalizer(wv[6]))
        for n in range(1, nmax + 1):
            for k2 in range(0, nmax + 1):
                for k4 in range(0, nmax + 1):
                    base = 3 * n + 2 * k2 + k4
                    lits = [-NA[n - 1]] + ([-T2[k2 - 1]] if k2 else []) + ([-T4[k4 - 1]] if k4 else [])
                    if base >= wlt - 1e-9:
                        c.add(lits)
                        break
                    k6max = int(math.floor((wlt - base - 1e-9) / w6))
                    if k6max < nmax:
                        c.add(lits + [-T6[k6max]])
    meta = {"R": R, "L": L, "par": par, "u": u, "v": v, "act": act}
    return c, meta


def decode(model_lits, meta):
    pos = set(l for l in model_lits if l > 0)
    states = []
    for k in range(meta.get("L", 2 * meta["R"])):
        for arr in (meta["u"][k], meta["v"][k]):
            val = 0
            for i in range(32):
                for j in range(6):
                    val = (val << 1) | (1 if arr[i][j] in pos else 0)
            states.append(val)
    return states  # st0,st1,st2,st3 per round (u0,v0,u1,v1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--R", type=int, required=True)
    ap.add_argument("--K", type=int)
    ap.add_argument("--pairge", type=int, nargs="*", default=[])
    ap.add_argument("--wlt", type=float)
    ap.add_argument("--pattern", type=str, help="comma list, '-' for free")
    ap.add_argument("--L", type=int)
    ap.add_argument("--par", type=int, default=0)
    ap.add_argument("--windows", type=str, help="json list of [start,len,lb]")
    ap.add_argument("--sums", type=str, help="json list of [[layers0based...], lo|null, hi|null] cube constraints")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    pat = None
    if a.pattern:
        pat = [None if x == "-" else (("ge", int(x[:-1])) if x.endswith("+") else int(x)) for x in a.pattern.split(",")]
    win = json.loads(a.windows) if a.windows else None
    c, meta = build(a.R, a.K, a.pairge, a.wlt, pattern=pat, L=a.L, par=a.par, windows=win, sums=json.loads(a.sums) if a.sums else None)
    c.write(a.out, comments=[" ".join(sys.argv)])
    json.dump({"R": meta["R"], "L": meta["L"], "par": meta["par"], "u": meta["u"], "v": meta["v"], "act": meta["act"]}, open(a.out + ".map.json", "w"))
    print("vars", c.nv, "clauses", len(c.cl))
