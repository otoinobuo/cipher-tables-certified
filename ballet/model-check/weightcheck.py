#!/usr/bin/env python3
"""Check the non-component clauses CLAASP adds to the 8-round Ballet model used in the certificates:
 (1) fixed variables: every key-difference bit is a negative unit clause and one clause says the plaintext
     difference is non-zero (and nothing else);
 (2) the weight constraint sum(hw) <= k (CLAASP's sequential counter over the hw bits, aux dummy_hw_0_i_j):
     A: CLAASP counter AND sum(hw) >= k+1 -> UNSAT ; B: sum(hw) <= k AND dummy_hw_0_i_j := [hw_0+..+hw_i >= j+1]
     AND not(CLAASP counter) -> UNSAT. sum(hw) >= k+1 is computed by an independent exact prefix counter.
k = 36 (128/128) and 37 (256/256), as in the certificates."""
import sys, os, re
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]; os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
from claasp.cipher_modules.models.sat.sat_models.sat_xor_differential_model import SatXorDifferentialModel
from claasp.cipher_modules.models.utils import get_single_key_scenario_format_for_fixed_values
from pysat.solvers import Cadical153
def run(size, k):
    c = BalletBlockCipher(block_bit_size=size, key_bit_size=size, number_of_rounds=8)
    m = SatXorDifferentialModel(c)
    m.build_xor_differential_trail_model(weight=k, fixed_variables=get_single_key_scenario_format_for_fixed_values(c))
    comp = set()
    for x in c.get_all_components(): comp |= set(x.sat_xor_differential_propagation_constraints(m)[1])
    rest = [x for x in m._model_constraints if x not in comp]
    keyu = [x for x in rest if re.fullmatch(r"-key_\d+", x)]
    pt = [x for x in rest if x.startswith("plaintext")]
    W = [x for x in rest if x not in keyu and x not in pt]
    ok1 = sorted(int(x[5:]) for x in keyu) == list(range(size)) and len(pt) == 1 and \
          pt[0].split() == [f"plaintext_{i}" for i in range(size)]
    ids = {}
    def v(nm):
        if nm not in ids: ids[nm] = len(ids) + 1
        return ids[nm]
    CL = [[(-v(t[1:]) if t.startswith("-") else v(t)) for t in cl.split()] for cl in W]
    names = set(re.sub(r"^-", "", t) for cl in W for t in cl.split())
    hwn = {n for n in names if n.startswith("hw_")}; dn = {n for n in names if n.startswith("dummy_hw_0_")}
    assert names == hwn | dn, names - hwn - dn
    # counter order: dummy_hw_0_i_0 is implied by x_i ("-x_i dummy_hw_0_i_0"); last x has no dummy
    order = {}
    for cl in W:
        t = cl.split()
        if len(t) == 2 and t[0].startswith("-hw_") and re.fullmatch(r"dummy_hw_0_\d+_0", t[1]):
            order[int(t[1].split("_")[3])] = t[0][1:]
    N = len(order) + 1
    last = (hwn - set(order.values())); assert len(last) == 1; order[N - 1] = last.pop()
    X = [v(order[i]) for i in range(N)]
    nv = len(ids)
    def counter(cls):  # exact prefix counter: s[i][j] <-> x_0+..+x_i >= j+1, j = 0..k
        nonlocal nv
        s = []
        for i in range(N):
            row = []
            for j in range(k + 1):
                nv += 1; y = nv
                if i == 0:
                    if j == 0: cls += [[-y, X[0]], [y, -X[0]]]
                    else: cls.append([-y])
                else:
                    a = s[i-1][j]; b = s[i-1][j-1] if j > 0 else None
                    if b is None:  # y <-> a or x_i
                        cls += [[-y, a, X[i]], [y, -a], [y, -X[i]]]
                    else:          # y <-> a or (x_i and b)
                        cls += [[-y, a, X[i]], [-y, a, b], [y, -a], [y, -X[i], -b]]
                row.append(y)
            s.append(row)
        return s
    cl = list(CL); s = counter(cl); cl.append([s[N-1][k]])
    with Cadical153(bootstrap_with=cl) as S: A = not S.solve()
    cl = []; s = counter(cl); cl.append([-s[N-1][k]])
    for n in dn:
        _, _, _, i, j = n.split("_"); i, j = int(i), int(j)
        cl += [[-ids[n], s[i][j]], [ids[n], -s[i][j]]]
    neg = []
    for c0 in CL:
        nv += 1; y = nv; cl += [[-y, -l] for l in c0]; neg.append(y)
    cl.append(neg)
    with Cadical153(bootstrap_with=cl) as S: B = not S.solve()
    allhw_model = {t.lstrip("-") for c0 in m._model_constraints for t in c0.split() if t.lstrip("-").startswith("hw_")}
    cover = allhw_model == set(order.values())
    print(size, "k", k, "fixed-vars ok", ok1, "counter over", N, "hw bits (all hw bits of the model:", cover, ")",
          "A", A, "B", B)
    return ok1 and A and B and cover
ok = all([run(128, 36), run(256, 37)])
print("ALL OK" if ok else "SOME FAIL")
