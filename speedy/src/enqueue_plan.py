"""Create queue jobs for the full SPEEDY plan (own code). Run once."""
import json, os, itertools, subprocess
BASE = os.path.expanduser("~/exp_runs/speedy-alzette-20261120"); Q = os.path.join(BASE, "q")
os.makedirs(os.path.join(Q, "pending"), exist_ok=True)
def win(L):
    return subprocess.run(["python3", "-I", f"{BASE}/src/mkwin.py", f"{BASE}/runs/sp_win.json", str(L)], capture_output=True, text=True).stdout.strip()
SPL = lambda last: [{"layers": [0], "values": [[1, 1], [2, 2], [3, 3], [4, 4], [5, None]]},
                    {"layers": [last], "values": [[1, 1], [2, 2], [3, 3], [4, 4], [5, None]]}]
def put(prio, j):
    j["prio"] = prio
    json.dump(j, open(os.path.join(Q, "pending", f"{prio:03d}_{j['name']}.json"), "w"))
n = 0
# task 1: 4 rounds, total<=33, every pair across MC <= 14 (pairs >=15 already closed: p1,p2,p3 x6)
V1 = [[0, 8]] + [[v, v] for v in range(9, 15)]
W8 = win(8)
for a, b, c in itertools.product(range(len(V1)), repeat=3):
    sums = [[[1, 2]] + V1[a], [[3, 4]] + V1[b], [[5, 6]] + V1[c]]
    sums = [[s[0], s[1], s[2]] for s in sums]
    put(10, {"task": "T1", "name": f"T1_{a}{b}{c}", "gen": ["--R", "4", "--K", "33", "--windows", W8],
             "sums": json.dumps(sums), "kto": 10800, "proof": True, "dto": 14400, "split": SPL(7)}); n += 1
# task 2: 3 rounds <=22
V2 = [[0, 8]] + [[v, v] for v in range(9, 13)] + [[13, None]]
W6 = win(6)
for a, b in itertools.product(range(len(V2)), repeat=2):
    sums = [[[1, 2]] + V2[a], [[3, 4]] + V2[b]]
    put(20, {"task": "T2", "name": f"T2_{a}{b}", "gen": ["--R", "3", "--K", "22", "--windows", W6],
             "sums": json.dumps(sums), "kto": 10800, "proof": True, "dto": 14400, "split": SPL(5)}); n += 1
# task 3: 3 rounds, weight < 76.1503749 (T18 weight 76.15037499), actives <= 25
V3 = [[0, 8]] + [[v, v] for v in range(9, 15)] + [[15, None]]
for a, b in itertools.product(range(len(V3)), repeat=2):
    sums = [[[1, 2]] + V3[a], [[3, 4]] + V3[b]]
    put(30, {"task": "T3", "name": f"T3_{a}{b}", "gen": ["--R", "3", "--K", "25", "--wlt", "76.1503749", "--windows", W6],
             "sums": json.dumps(sums), "kto": 14400, "proof": True, "dto": 14400, "split": SPL(5)}); n += 1
# task 4: 5 rounds <=44, single timing run, no proof
put(40, {"task": "T4", "name": "T4_r5_k44", "gen": ["--R", "5", "--K", "44", "--windows", win(10)],
         "kto": 86400, "proof": False, "dto": 0, "split": []}); n += 1
print("jobs", n)
