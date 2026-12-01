#!/usr/bin/env python3
"""Check the SAT clauses CLAASP emits for every non-MODADD component of 8-round Ballet (XOR, ROTATE,
intermediate/cipher output, constant) against the exact XOR-differential relation of that component:
 A: clauses AND (out != f(in))  -> UNSAT ;  B: (out = f(in)) AND not clauses -> UNSAT (the only auxiliary
variables are CLAASP's partial sums of multi-input XORs, set to their intended values in B).
f: XOR -> bitwise XOR of the k input chunks; ROTATE by a<0 -> rotate left by -a (Ballet spec: rotl 6, 9, 15, 14
and the key-schedule rotations); outputs -> copy; constant -> zero difference. Bit 0 = MSB.
Together with lmcheck.py (MODADD) this covers every component of the model."""
import sys, os, collections
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]; os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
from claasp.cipher_modules.models.sat.sat_models.sat_xor_differential_model import SatXorDifferentialModel
from claasp.cipher_modules.models.utils import get_single_key_scenario_format_for_fixed_values
from pysat.solvers import Cadical153
def run(size):
    c = BalletBlockCipher(block_bit_size=size, key_bit_size=size, number_of_rounds=8)
    m = SatXorDifferentialModel(c)
    m.build_xor_differential_trail_model(weight=37, fixed_variables=get_single_key_scenario_format_for_fixed_values(c))
    allc = set(m._model_constraints); res = collections.Counter(); bad = []
    for comp in c.get_all_components():
        typ = comp.type; d = comp.description[0] if comp.description else None
        if d == "MODADD": continue
        _, cons = comp.sat_xor_differential_propagation_constraints(m)
        ids = {}
        def v(nm):
            if nm not in ids: ids[nm] = len(ids) + 1
            return ids[nm]
        n = comp.output_bit_size
        ins = [v(f"{l}_{p}") for l, ps in zip(comp.input_id_links, comp.input_bit_positions) for p in ps]
        out = [v(f"{comp.id}_{i}") for i in range(n)]
        CL = [[(-v(t[1:]) if t.startswith("-") else v(t)) for t in cl.split()] for cl in cons]
        if typ == "constant": ref = [[] for _ in range(n)]           # out_i = 0
        elif d == "XOR":
            k = len(ins) // n; ref = [[ins[j * n + i] for j in range(k)] for i in range(n)]
        elif d == "ROTATE":
            a = comp.description[1]; assert a < 0, comp.description
            ref = [[ins[(i + a) % n]] for i in range(n)]  # MUTANT: rotate right
        elif typ in ("intermediate_output", "cipher_output"): ref = [[ins[i]] for i in range(n)]
        else: bad.append((comp.id, "unknown type", typ, d)); continue
        auxdef = {}   # multi-input XOR: CLAASP chains partial sums inter_j_<id>_i = chunk_0 ^ ... ^ chunk_{j+1}
        if d == "XOR":
            k = len(ins) // n
            for j in range(k - 2):
                for i in range(n):
                    nm = f"inter_{j}_{comp.id}_{i}"
                    if nm in ids: auxdef[ids[nm]] = [ins[t * n + i] for t in range(j + 2)]
        aux = set(abs(l) for cl in CL for l in cl) - set(ins) - set(out) - set(auxdef)
        nv = len(ids)
        def xorv(cls, xs):
            nonlocal nv
            if not xs: nv += 1; cls.append([-nv]); return nv
            y = xs[0]
            for x in xs[1:]:
                nv += 1; z = nv; cls += [[-z, y, x], [-z, -y, -x], [z, -y, x], [z, y, -x]]; y = z
            return y
        cl = list(CL); diffs = []
        for i in range(n):
            r = xorv(cl, ref[i]); diffs.append(xorv(cl, [out[i], r]))
        cl.append(diffs)
        with Cadical153(bootstrap_with=cl) as s: A = not s.solve()
        cl = []
        for i in range(n):
            r = xorv(cl, ref[i]); cl += [[-out[i], r], [out[i], -r]]
        for a_, xs in auxdef.items():
            r = xorv(cl, xs); cl += [[-a_, r], [a_, -r]]
        neg = []
        for c0 in CL:
            nv += 1; y = nv; cl += [[-y, -l] for l in c0]; neg.append(y)
        cl.append(neg)
        with Cadical153(bootstrap_with=cl) as s: B = not s.solve()
        D = all(x in allc for x in cons)
        good = A and B and D and not aux
        res[(typ, d, good)] += 1
        if not good: bad.append((comp.id, typ, d, A, B, D, len(aux)))
    print(size, dict(res)); [print("  FAIL", b) for b in bad[:10]]
    return not bad
ok = run(128)
print("ALL OK" if ok else "SOME FAIL")
