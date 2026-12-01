#!/usr/bin/env python3
"""Independent Ballet differential trail checker (single-key, no CLAASP).
Round (i < r-1): X0'=X1, X1'=(X0<<<6)+((X1^X2)<<<9), X2'=(X3<<<15)+((X1^X2)<<<14), X3'=X2
Last round: same values, output order (X1', X0', X3', X2') (swap omitted).
Weight of each modular addition alpha+beta->gamma by Lipmaa-Moriai."""
import sys, json

def rotl(x, r, w): return ((x << r) | (x >> (w - r))) & ((1 << w) - 1)

def lm(a, b, c, w):
    m = (1 << w) - 1
    eq = lambda x, y, z: (~(x ^ y) & ~(x ^ z)) & m
    if eq((a << 1) & m, (b << 1) & m, (c << 1) & m) & (a ^ b ^ c ^ ((b << 1) & m)):
        return None
    return bin(~eq(a, b, c) & (m >> 1)).count("1")

def split(x, n):
    w = n // 4; m = (1 << w) - 1
    return [(x >> (w * (3 - i))) & m for i in range(4)]

def check(n, pt, outs):
    """pt: input diff int; outs: list of r state diffs (after each round; last = cipher output)."""
    w = n // 4
    r = len(outs)
    states = [split(pt, n)] + [split(o, n) for o in outs]
    total, per, ok, notes = 0, [], True, []
    for i in range(r):
        x0, x1, x2, x3 = states[i]
        y = states[i + 1]
        if i == r - 1:
            y0, y1, y2, y3 = y[1], y[0], y[3], y[2]
        else:
            y0, y1, y2, y3 = y
        t = x1 ^ x2
        if y0 != x1 or y3 != x2:
            ok = False; notes.append(f"round {i}: xor branch mismatch")
        wa = lm(rotl(x0, 6, w), rotl(t, 9, w), y1, w)
        wb = lm(rotl(x3, 15, w), rotl(t, 14, w), y2, w)
        if wa is None or wb is None:
            ok = False; notes.append(f"round {i}: impossible modadd ({wa},{wb})")
            wa = wa or 0; wb = wb or 0
        per.append(wa + wb); total += wa + wb
    if pt == 0:
        ok = False; notes.append("zero input difference")
    return {"valid": ok, "total": total, "per_round": per, "notes": notes}

if __name__ == "__main__":
    d = json.load(open(sys.argv[1]))
    print(json.dumps(check(d["n"], int(d["plaintext"], 16), [int(x, 16) for x in d["round_outputs"]])))
