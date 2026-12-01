import sys, os, json
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-r8-256-20261127/scripts"))
import cnfgen
v, W = cnfgen.build(8, 38, True, [[[1], 11, 11], [[8], 7, 7]], "sanity/s38_11_7.cnf", "sanity k<=38 W1=11 W8=7")
json.dump({"variables": v, "W": W}, open("sanity/vars_s38.json", "w"))
print("per-round hw vars", [len(w) for w in W])
