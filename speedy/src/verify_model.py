"""Decode a kissat model and check it independently against the cipher spec (own code)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
cnf, out = sys.argv[1], sys.argv[2]
meta = json.load(open(cnf + ".map.json"))
lits = []
for line in open(out):
    if line.startswith("v "):
        lits += [int(x) for x in line.split()[1:]]
# check all clauses satisfied
pos = set(l for l in lits if l > 0)
asg = {abs(l): l > 0 for l in lits if l != 0}
bad = 0
for line in open(cnf):
    if line[0] in "cp":
        continue
    c = [int(x) for x in line.split()[:-1]]
    if not any(asg.get(abs(l), False) == (l > 0) for l in c):
        bad += 1
print("unsatisfied clauses:", bad)
if meta.get("kind") == "alzette":
    import alzette
    alzette.report(meta, pos)
else:
    from speedy import check_trail
    from speedy_cnf import decode
    st = decode(lits, meta)
    R = meta["R"]
    if meta.get("L", 2 * R) != 2 * R or meta.get("par", 0):
        print("partial-window model; layer actives:", [sum(1 for i in range(32) if any(x in set(l for l in lits if l>0) for x in meta["u"][k][i])) for k in range(meta["L"])])
        sys.exit(0)
    print("trail:", " ".join(f"{x:048x}" for x in st))
    print("check:", check_trail(st, R))
