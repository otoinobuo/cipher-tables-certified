#!/usr/bin/env python3
"""Fix a published upstream trail (all round-output differences) in CLAASP's model and solve at k and k-1."""
import sys, os, json, glob, subprocess, time
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
from claasp.cipher_modules.models.sat.sat_models.sat_xor_differential_model import SatXorDifferentialModel
from claasp.cipher_modules.models.sat.utils import utils as sat_utils
from claasp.cipher_modules.models.utils import set_fixed_variables, integer_to_bit_list, get_single_key_scenario_format_for_fixed_values
RUN = os.path.expanduser("~/exp_runs/ballet-recheck-20261115")
KISSAT = os.path.expanduser("~/kissat/build/kissat")
f, n, R, k = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
o = json.load(open(f)); cv = o["components_values"]
h = lambda s: int(s.replace("0x", ""), 16)
cipher = BalletBlockCipher(block_bit_size=n, key_bit_size=n, number_of_rounds=R)
ro = [c.id for c in cipher.get_all_components() if c.type == "intermediate_output" and c.description[0] == "round_output"]
co = [c.id for c in cipher.get_all_components() if c.type == "cipher_output"][0]
fixed = [x for x in get_single_key_scenario_format_for_fixed_values(cipher) if x["component_id"] != "plaintext"]
fixed.append(set_fixed_variables("plaintext", "equal", list(range(n)), integer_to_bit_list(h(cv["plaintext"]["value"]), n, "big")))
for cid in ro + [co]:
    fixed.append(set_fixed_variables(cid, "equal", list(range(n)), integer_to_bit_list(h(cv[cid]["value"]), n, "big")))
for kk in (k, k - 1):
    model = SatXorDifferentialModel(cipher)
    model.build_xor_differential_trail_model(weight=kk, fixed_variables=fixed)
    variables, numerical_cnf = sat_utils.create_numerical_cnf(model._model_constraints)
    path = f"{RUN}/cnf/fixed_b{n}_{R}R_k{kk}.cnf"
    open(path, "w").write(sat_utils.numerical_cnf_to_dimacs(variables, numerical_cnf) + "\n")
    t0 = time.time()
    p = subprocess.run(["timeout", "600", "nice", "-n", "15", KISSAT, "-q", "-n", path], capture_output=True, text=True)
    st = [l for l in p.stdout.splitlines() if l.startswith("s ")]
    print(f"upstream {n}/{n} {R}R trail fixed in CLAASP model, weight<={kk}: {st[0].split()[1] if st else 'UNKNOWN'} ({time.time()-t0:.1f}s)")
    os.remove(path)
