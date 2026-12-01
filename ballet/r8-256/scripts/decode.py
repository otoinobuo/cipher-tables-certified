#!/usr/bin/env python3
"""Decode a kissat SAT output for a cube CNF (CLAASP vars first) and re-check with check_trail.py.
Usage: decode.py vars.json kissat_stdout_file"""
import sys, os, json
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp"]
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-recheck-20261115/scripts"))
import check_trail
d = json.load(open(sys.argv[1])); variables = d["variables"]
val = {}
for l in open(sys.argv[2]):
    if l.startswith("v "):
        for x in l.split()[1:]:
            x = int(x)
            if x: val[abs(x)] = x > 0
per = [sum(val.get(v, False) for v in w) for w in d["W"]]
name = {i + 1: v for i, v in enumerate(variables)}
# reconstruct round outputs from CLAASP names (big-endian bit 0 = MSB)
from collections import defaultdict
words = defaultdict(dict)
for i, v in name.items():
    p, _, b = v.rpartition("_")
    if b.isdigit(): words[p][int(b)] = val.get(i, False)
def toint(p):
    w = words[p]; n = len(w); return sum(1 << (n - 1 - b) for b, x in w.items() if x)
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
cipher = BalletBlockCipher(block_bit_size=256, key_bit_size=256, number_of_rounds=8)
ro = [c.id for c in cipher.get_all_components() if c.type == "intermediate_output" and c.description[0] == "round_output"]
co = [c.id for c in cipher.get_all_components() if c.type == "cipher_output"][0]
pt = toint("plaintext")
outs = [toint(p) for p in ro] + [toint(co)]
chk = check_trail.check(256, pt, outs)
print(json.dumps({"hw_per_round": per, "hw_total": sum(per), "n_round_outputs": len(outs), "check": chk,
                  "plaintext": hex(pt)}))
