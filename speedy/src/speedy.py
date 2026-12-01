"""SPEEDY-r-192: own implementation from the specification (LMMR21 / ePrint 2026/2746 Sec.2.1).
State: 32 rows x 6 columns; bit (i,j) is bit number 6*i+j of the 192-bit string (MSB first).
Row value for the S-box: x[i][0] is the MSB of the 6-bit S-box input.
"""
import math

SBOX = [0x08, 0x00, 0x09, 0x03, 0x38, 0x10, 0x29, 0x13, 0x0C, 0x0D, 0x04, 0x07, 0x30, 0x01, 0x20, 0x23,
        0x1A, 0x12, 0x18, 0x32, 0x3E, 0x16, 0x2C, 0x36, 0x1C, 0x1D, 0x14, 0x37, 0x34, 0x05, 0x24, 0x27,
        0x02, 0x06, 0x0B, 0x0F, 0x33, 0x17, 0x21, 0x15, 0x0A, 0x1B, 0x0E, 0x1F, 0x31, 0x11, 0x25, 0x35,
        0x22, 0x26, 0x2A, 0x2E, 0x3A, 0x1E, 0x28, 0x3C, 0x2B, 0x3B, 0x2F, 0x3F, 0x39, 0x19, 0x2D, 0x3D]
ALPHA = (0, 1, 5, 9, 15, 21, 26)
RC_HEX = ["243f6a8885a308d313198a2e03707344a4093822299f31d0",
          "082efa98ec4e6c89452821e638d01377be5466cf34e90c6c",
          "c0ac29b7c97c50dd3f84d5b5b54709179216d5d98979fb1b",
          "d1310ba698dfb5ac2ffd72dbd01adfb7b8e1afed6a267e96",
          "ba7c9045f12c7f9924a19947b3916cf70801f2e2858efc16",
          "636920d871574e69a458fea3f4933d7e0d95748f728eb658",
          "718bcd5882154aee7b54a41dc25a59b59c30d5392af26013",
          "c5d1b023286085f0ca417918b8db38ef8e79dcb0603a180e"]
INV = [0] * 64
for a, b in enumerate(SBOX):
    INV[b] = a


def int_to_state(v):
    bits = [(v >> (191 - k)) & 1 for k in range(192)]
    return [bits[6 * i:6 * i + 6] for i in range(32)]


def state_to_int(s):
    v = 0
    for i in range(32):
        for j in range(6):
            v = (v << 1) | s[i][j]
    return v


def row_val(r):
    return sum(r[j] << (5 - j) for j in range(6))


def val_row(v):
    return [(v >> (5 - j)) & 1 for j in range(6)]


def SB(s):
    return [val_row(SBOX[row_val(r)]) for r in s]


def SC(s):
    return [[s[(i + j) % 32][j] for j in range(6)] for i in range(32)]


def MC(s):
    return [[sum(s[(i + a) % 32][j] for a in ALPHA) & 1 for j in range(6)] for i in range(32)]


def XOR(s, t):
    return [[s[i][j] ^ t[i][j] for j in range(6)] for i in range(32)]


def PB(k):
    # key bit permutation: new bit m = old bit (7m+1) mod 192
    bits = [x for r in k for x in r]
    nb = [bits[(7 * m + 1) % 192] for m in range(192)]
    return [nb[6 * i:6 * i + 6] for i in range(32)]


def encrypt(pt, key, R):
    s = int_to_state(pt)
    k = int_to_state(key)
    s = XOR(s, k)
    for r in range(R - 1):
        s = SC(SB(SC(SB(s))))
        s = MC(s)
        k = PB(k)
        s = XOR(s, k)
        s = XOR(s, int_to_state(int(RC_HEX[r], 16)))
    s = SB(SC(SB(s)))
    k = PB(k)
    s = XOR(s, k)
    return state_to_int(s)


def ddt():
    d = [[0] * 64 for _ in range(64)]
    for x in range(64):
        for a in range(64):
            d[a][SBOX[x] ^ SBOX[x ^ a]] += 1
    return d


DDT = ddt()


def check_trail(states, R):
    """states: list of 4R ints (st0,st1,st2,st3 per round as in ePrint 2026/2746 App. C).
    Returns (ok, n_active, weight, per-layer actives, msg)."""
    assert len(states) == 4 * R
    S = [int_to_state(v) for v in states]
    act = []
    w = 0.0
    for r in range(R):
        a0, a1, a2, a3 = S[4 * r:4 * r + 4]
        for (x, y) in ((a0, a1), (a2, a3)):
            n = 0
            for i in range(32):
                u, v = row_val(x[i]), row_val(y[i])
                if DDT[u][v] == 0:
                    return (False, None, None, act, f"round {r} row {i}: DDT[{u:02x}][{v:02x}]=0")
                if u:
                    n += 1
                    w += -math.log2(DDT[u][v] / 64)
            act.append(n)
        if SC(a1) != a2:
            return (False, None, None, act, f"round {r}: st2 != SC(st1)")
        if r + 1 < R:
            if MC(SC(a3)) != S[4 * r + 4]:
                return (False, None, None, act, f"round {r}->{r+1}: st0 != MC(SC(st3))")
    if sum(act) == 0:
        return (False, 0, 0, act, "trivial")
    return (True, sum(act), w, act, "ok")


if __name__ == "__main__":
    import json, sys
    pt = 0xA13A632451070E4382A27F26A40682F3FE9FF68028D24FDB
    key = 0x764C4F6254E1BFF208E95862428FAED01584F4207A7E8477
    ct6 = encrypt(pt, key, 6)
    print("SPEEDY-6-192 ct =", f"{ct6:048X}", "expected ED3D0EA11C427BD32570DF41C6FD66EBBF4916E760ED0943",
          "MATCH" if ct6 == 0xED3D0EA11C427BD32570DF41C6FD66EBBF4916E760ED0943 else "MISMATCH")
    # DDT stats
    vals = sorted(set(v for a in range(1, 64) for v in DDT[a] if v))
    print("DDT nonzero values (a!=0):", vals)
    if len(sys.argv) > 1:
        T = json.load(open(sys.argv[1]))
        for name, t in T.items():
            print(name, t["rounds"], check_trail([int(h, 16) for h in t["states"]], t["rounds"]))
