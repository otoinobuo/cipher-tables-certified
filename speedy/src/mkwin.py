"""print windows json for an L-layer model starting parity par, from verified sp_win.json"""
import json, sys
B = json.load(open(sys.argv[1])); L = int(sys.argv[2]); par = int(sys.argv[3]) if len(sys.argv) > 3 else 0
w = []
for st in range(L):
    for ln in range(2, L):
        if st + ln <= L:
            k = f"{ln}:{(par + st) % 2}"
            if k in B:
                w.append([st, ln, B[k]])
print(json.dumps(w).replace(" ", ""))
