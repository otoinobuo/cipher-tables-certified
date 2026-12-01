"""Save a trail (internal states) as results/<tag>.json in paper/CLAASP convention, after independent check.
If lighter than the published bound, also write results/FOUND_<cipher>_R<r>_w<w>.json."""
import os, json, time, sys
sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import to_paper, check_states
RUN = os.path.expanduser("~/exp_runs/ballet-ub-20261119")
PUB = {128: {10: 57, 11: 64, 12: 75, 13: 84, 14: 91, 15: 105, 16: 127},
       256: {9: 48, 10: 58, 11: 66, 12: 79, 13: 89, 14: 102, 15: 141, 16: 153}}
def save(n, states, method, extra=None):
    c = check_states(n, states); R = len(states) - 1
    assert c["valid"], c
    pt, outs = to_paper(n, states)
    rec = {"cipher": f"Ballet-{n}/{n}", "n": n, "key": n, "rounds": R, "weight": c["total"], "per_round": c["per_round"],
           "plaintext": hex(pt), "round_outputs": [hex(x) for x in outs], "convention": "paper/CLAASP: round_outputs[i] = output of round i, last round without branch swap; key difference 0",
           "independent_check": c, "claasp_check": None, "method": method, "found": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "published_bound": PUB.get(n, {}).get(R)}
    if extra: rec.update(extra)
    tag = f"b{n}_R{R}_w{c['total']}_{abs(hash(tuple(states))) % 10**8:08d}"
    path = f"{RUN}/results/{tag}.json"
    if not os.path.exists(path): json.dump(rec, open(path, "w"), indent=1)
    pb = rec["published_bound"]
    if pb is not None and c["total"] < pb:
        fp = f"{RUN}/results/FOUND_Ballet{n}_R{R}_w{c['total']}.json"
        if not os.path.exists(fp): json.dump(rec, open(fp, "w"), indent=1)
    return path, c["total"]
