#!/usr/bin/env python3
"""Ballet differential (single-key) trail search with CLAASP's own SatXorDifferentialModel.
Builds CLAASP's DIMACS for weight <= k, solves with kissat (nice 15, timeout), parses with CLAASP,
then re-checks the trail independently with check_trail.py (Lipmaa-Moriai)."""
import sys, os, json, time, subprocess, argparse
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
os.environ["PATH"] = f"{BASE}/espresso-logic/bin:" + os.environ["PATH"]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
from claasp.cipher_modules.models.sat.sat_models.sat_xor_differential_model import SatXorDifferentialModel
from claasp.cipher_modules.models.sat.utils import utils as sat_utils
from claasp.cipher_modules.models.utils import get_single_key_scenario_format_for_fixed_values
from claasp.cipher_modules.models.utils import convert_solver_solution_to_dictionary
RUN = os.path.expanduser("~/exp_runs/ballet-recheck-20261115")
sys.path.insert(0, f"{RUN}/scripts")
import check_trail
SOLVERS = {"kissat": os.path.expanduser("~/kissat/build/kissat"), "cadical": os.path.expanduser("~/cadical/build/cadical")}

def build(n, kbits, rounds, k):
    cipher = BalletBlockCipher(block_bit_size=n, key_bit_size=kbits, number_of_rounds=rounds)
    model = SatXorDifferentialModel(cipher)
    fixed = get_single_key_scenario_format_for_fixed_values(cipher)  # key diff = 0, plaintext diff != 0
    model.build_xor_differential_trail_model(weight=k, fixed_variables=fixed)
    variables, numerical_cnf = sat_utils.create_numerical_cnf(model._model_constraints)
    dimacs = sat_utils.numerical_cnf_to_dimacs(variables, numerical_cnf)
    return cipher, model, variables, dimacs

def solve(solver, path, timeout):
    t0 = time.time()
    cmd = ["timeout", str(timeout), "nice", "-n", "15", SOLVERS[solver], "-q", path]
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    out = p.stdout.splitlines()
    s = [l for l in out if l.startswith("s ")]
    status = s[0].split()[1] if s else "UNKNOWN"
    values = []
    if status == "SATISFIABLE":
        for l in out:
            if l.startswith("v "): values.extend(l.split()[1:])
        values = values[:-1]
    return status, dt, values

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=128)
    ap.add_argument("--key", type=int, default=128)
    ap.add_argument("--rounds", type=int, required=True)
    ap.add_argument("--k", type=int, required=True)
    ap.add_argument("--solver", default="kissat")
    ap.add_argument("--timeout", type=int, default=3600)
    a = ap.parse_args()
    tag = f"b{a.n}k{a.key}_{a.rounds}R_k{a.k}_{a.solver}"
    t0 = time.time()
    cipher, model, variables, dimacs = build(a.n, a.key, a.rounds, a.k)
    tb = time.time() - t0
    nv, nc = dimacs.split("\n")[0].split()[2:4]
    path = f"{RUN}/cnf/{tag}.cnf"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f: f.write(dimacs + "\n")
    status, dt, values = solve(a.solver, path, a.timeout)
    res = {"n": a.n, "key": a.key, "rounds": a.rounds, "k": a.k, "solver": a.solver, "status": status,
           "build_s": round(tb, 1), "solve_s": round(dt, 1), "vars": int(nv), "clauses": int(nc),
           "end": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if status == "SATISFIABLE":
        v2v = model._get_solver_solution_parsed(variables, values)
        comp, total = model._parse_solver_output(v2v)
        sol = convert_solver_solution_to_dictionary(cipher, "xor_differential", a.solver, dt, 0, comp, float(total))
        comps = sol["components_values"]
        res["claasp_weight"] = sol["total_weight"]
        res["plaintext"] = comps["plaintext"]["value"]
        ro = [c.id for c in cipher.get_all_components() if c.type == "intermediate_output" and c.description[0] == "round_output"]
        co = [c.id for c in cipher.get_all_components() if c.type == "cipher_output"][0]
        res["round_outputs"] = [comps[r]["value"] for r in ro] + [comps[co]["value"]]
        res["modadd_weights"] = {k: v["weight"] for k, v in comps.items() if k.startswith("modadd")}
        chk = check_trail.check(a.n, int(res["plaintext"], 16), [int(x, 16) for x in res["round_outputs"]])
        res["independent"] = chk
        res["match"] = chk["valid"] and chk["total"] == int(round(float(res["claasp_weight"])))
    os.remove(path)  # keep disk small; rebuildable
    os.makedirs(f"{RUN}/results", exist_ok=True)
    json.dump(res, open(f"{RUN}/results/{tag}.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("modadd_weights",)}))

if __name__ == "__main__":
    main()
