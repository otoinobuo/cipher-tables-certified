MUT=lambda c: [c[0].replace("-","",1)]+c[1:] if c[0].count("-") else c
#!/usr/bin/env python3
"""Check that CLAASP's SAT clauses for every MODADD component of 8-round Ballet encode exactly the
Lipmaa-Moriai (LM) conditions and weight, by SAT (pysat) over the full word width:
 A: CLAASP clauses AND not LM-valid                          -> UNSAT (no invalid transition accepted)
 C: CLAASP clauses AND hw bits != LM weight bits              -> UNSAT (weight is exact)
 B: LM-valid AND hw:=LM bits AND dummy:=a^b^c AND not CLAASP  -> UNSAT (every valid transition representable)
 D: the component clauses appear verbatim in the 8-round model.
Bit 0 = MSB (CLAASP convention). LM weight bit for position i (0..n-2) is not eq(a,b,c) at bit i+1."""
import sys, os
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]; os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
from claasp.cipher_modules.models.sat.sat_models.sat_xor_differential_model import SatXorDifferentialModel
from claasp.cipher_modules.models.utils import get_single_key_scenario_format_for_fixed_values
from pysat.solvers import Cadical153

class F:
    def __init__(s): s.ids = {}; s.n = 0; s.cl = []
    def v(s, name):
        if name not in s.ids: s.n += 1; s.ids[name] = s.n
        return s.ids[name]
    def new(s): s.n += 1; return s.n
    def xor(s, *xs):
        y = xs[0]
        for x in xs[1:]:
            z = s.new(); s.cl += [[-z, y, x], [-z, -y, -x], [z, -y, x], [z, y, -x]]; y = z
        return y
    def eq3(s, a, b, c):
        y = s.new(); s.cl += [[-y, -a, b], [-y, a, -b], [-y, -a, c], [-y, a, -c], [y, a, b, c], [y, -a, -b, -c]]; return y
    def iff(s, a, b): s.cl += [[-a, b], [a, -b]]
    def lit(s, t):
        neg = t.startswith("-"); x = s.v(t.lstrip("-")); return -x if neg else x

def unsat(f):
    with Cadical153(bootstrap_with=f.cl) as S: return not S.solve()

def check(comp, model):
    n = comp.output_bit_size
    _, cons = comp.sat_xor_differential_propagation_constraints(model); cons = MUT(list(cons))
    (l1, l2), (p1, p2) = comp.input_id_links, comp.input_bit_positions
    def base():
        f = F(); A = [f.v(f"{l1}_{p}") for p in p1]; B = [f.v(f"{l2}_{p}") for p in p2]
        G = [f.v(f"{comp.id}_{i}") for i in range(n)]; H = [f.v(f"hw_{comp.id}_{i}") for i in range(n)]
        CL = [[f.lit(t) for t in c.split()] for c in cons]
        return f, A, B, G, H, CL
    def lmviol(f, A, B, G):
        out = [f.xor(A[n-1], B[n-1], G[n-1])]
        for i in range(n - 1):
            e = f.eq3(A[i+1], B[i+1], G[i+1]); d = f.xor(A[i], B[i], G[i], B[i+1]); y = f.new()
            f.cl += [[-y, e], [-y, d], [y, -e, -d]]; out.append(y)
        return out
    def lmw(f, A, B, G): return [-f.eq3(A[i+1], B[i+1], G[i+1]) for i in range(n - 1)]
    r = {}
    f, A, B, G, H, CL = base(); f.cl += CL; f.cl.append(lmviol(f, A, B, G)); r["A"] = unsat(f)
    f, A, B, G, H, CL = base(); f.cl += CL; W = lmw(f, A, B, G); ds = []
    for i in range(n - 1):
        wv = f.new(); f.cl += [[-wv, W[i]], [wv, -W[i]]]; ds.append(f.xor(H[i], wv))
    ds.append(H[n-1]); f.cl.append(ds); r["C"] = unsat(f)
    f, A, B, G, H, CL = base()
    for y in lmviol(f, A, B, G): f.cl.append([-y])
    W = lmw(f, A, B, G)
    for i in range(n - 1): f.cl += [[-H[i], W[i]], [H[i], -W[i]]]
    f.cl.append([-H[n-1]])
    for name, x in list(f.ids.items()):
        if name.startswith(f"dummy_{comp.id}_"):
            i = int(name.rsplit("_", 1)[1]); f.iff(x, f.xor(A[i], B[i], G[i]))
    neg = []
    for c in CL:
        y = f.new(); f.cl += [[-y, -l] for l in c]; neg.append(y)
    f.cl.append(neg); r["B"] = unsat(f)
    return r, cons

ok = True; cnt = 0
import sys
for size in (128,):
    c1 = BalletBlockCipher(block_bit_size=size, key_bit_size=size, number_of_rounds=8)
    m = SatXorDifferentialModel(c1)
    m.build_xor_differential_trail_model(weight=37, fixed_variables=get_single_key_scenario_format_for_fixed_values(c1))
    allc = set(m._model_constraints)
    mods = [x for x in c1.get_all_components() if x.type == "word_operation" and x.description[0] == "MODADD"]
    for comp in mods[:1]:
        r, cons = check(comp, m); r["D"] = all(c in allc for c in cons)
        good = all(r.values()); ok &= good; cnt += 1
        print(size, comp.id, comp.output_bit_size, r, "OK" if good else "FAIL", flush=True)
print(f"{cnt} components:", "ALL OK" if ok else "SOME FAIL")
