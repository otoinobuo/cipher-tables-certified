#!/usr/bin/env python3
"""CLAASP-side check of a saved trail: fix plaintext and all round outputs in CLAASP's SatXorDifferentialModel
(key diff 0) and solve with kissat at weight <= w (expect SAT) and <= w-1 (expect UNSAT).
Writes the outcome into the JSON ("claasp_check")."""
import sys, os, json, subprocess, time
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
from claasp.cipher_modules.models.sat.sat_models.sat_xor_differential_model import SatXorDifferentialModel
from claasp.cipher_modules.models.sat.utils import utils as sat_utils
from claasp.cipher_modules.models.utils import set_fixed_variables, integer_to_bit_list, get_single_key_scenario_format_for_fixed_values
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
KISSAT = os.path.expanduser("~/kissat/build/kissat")
for f in sys.argv[1:]:
    o = json.load(open(f)); n, R, w = o["n"], o["rounds"], o["weight"]
    cipher = BalletBlockCipher(block_bit_size=n, key_bit_size=n, number_of_rounds=R)
    ro = [c.id for c in cipher.get_all_components() if c.type == "intermediate_output" and c.description[0] == "round_output"]
    co = [c.id for c in cipher.get_all_components() if c.type == "cipher_output"][0]
    fixed = [x for x in get_single_key_scenario_format_for_fixed_values(cipher) if x["component_id"] != "plaintext"]
    fixed.append(set_fixed_variables("plaintext", "equal", list(range(n)), integer_to_bit_list(int(o["plaintext"], 16), n, "big")))
    for cid, v in zip(ro + [co], o["round_outputs"]):
        fixed.append(set_fixed_variables(cid, "equal", list(range(n)), integer_to_bit_list(int(v, 16), n, "big")))
    res = {}
    for kk in (w, w - 1):
        model = SatXorDifferentialModel(cipher)
        model.build_xor_differential_trail_model(weight=kk, fixed_variables=fixed)
        variables, numerical_cnf = sat_utils.create_numerical_cnf(model._model_constraints)
        path = f"{RUN}/cnf/verify_{os.getpid()}_{kk}.cnf"
        open(path, "w").write(sat_utils.numerical_cnf_to_dimacs(variables, numerical_cnf) + "\n")
        p = subprocess.run(["timeout", "900", "nice", "-n", "15", KISSAT, "-q", "-n", path], capture_output=True, text=True)
        st = [l for l in p.stdout.splitlines() if l.startswith("s ")]
        res[f"le_{kk}"] = st[0].split()[1] if st else "UNKNOWN"
        os.remove(path)
    res["claasp_weight_equals"] = res[f"le_{w}"] == "SATISFIABLE" and res[f"le_{w-1}"] == "UNSATISFIABLE"
    res["claasp_commit"] = "f2239d6"; res["checked"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    o["claasp_check"] = res; json.dump(o, open(f, "w"), indent=1)
    print(os.path.basename(f), res)
