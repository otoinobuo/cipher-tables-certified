import sys, os, math
BASE = os.path.expanduser("~/explore/aradi/claasp_src")
sys.path[:0] = [f"{BASE}/sagestub", f"{BASE}/claasp", os.path.expanduser("~/exp_runs/ballet-recheck-20261115/scripts")]
from claasp.ciphers.block_ciphers.ballet_block_cipher import BalletBlockCipher
import check_trail
tv = [(128,128,0xe60e830ca56ec84814fbd2579993d435,0xcd52c514213c9632514fb60a64840881,0xc1c2e89c1581d166f3c87b5999f87a9f),
 (128,256,0xc419afdd747886b9f8e6890a3db19fa3,0x8e1d7bede15b5fae9e67b09c734829149b5e7f8d02f49fccaa1437574d9f792b,0x636f07e9df66d2ec34d0ad3bb87e0f79),
 (256,256,0xfdc0bf9c6bfeb2ffd160128e5190af6cdad291114d953986de472ad8be6ea8c7,0x19f29ab90c31da41d2013ed7128338ad7eacb494fae0572801c30948454cb1ca,0x2d07ee91d634c27f3155f9e575bdc634acaa611e3654c4ce06ea130e9bc394ee)]
for n,k,p,key,c in tv:
    ci = BalletBlockCipher(block_bit_size=n, key_bit_size=k)
    print(f"TV {n}/{k} rounds={ci.number_of_rounds} match={ci.evaluate([p,key])==c}")
print("TV extra 128/128", BalletBlockCipher().evaluate([0x00000000000000010000000200000003,0x00000000000000040000000000000005])==0x911090B9308ACDD426341F12BE355B11)
# independent python reference of the round function vs CLAASP evaluate (key = 0 trivial check + random)
import random
def ref(n, pt, key, r):
    w=n//4; m=(1<<w)-1; R=lambda x,s: check_trail.rotl(x,s,w)
    X=check_trail.split(pt,n); k0=key>>(n//2); k1=key&((1<<(n//2))-1); hm=(1<<(n//2))-1
    for i in range(r):
        skL, skR = k0>>w, k0&m
        t=X[1]^X[2]
        a=(R(X[0],6)+R(t,9))&m; b=(R(X[3],15)+R(t,14))&m
        if i<r-1: X=[X[1]^skL, a, b, X[2]^skR]
        else: X=[a, X[1]^skL, X[2]^skR, b]
        kt=k1; k1=k0 ^ (((k1<<3)|(k1>>(n//2-3)))&hm) ^ (((k1<<5)|(k1>>(n//2-5)))&hm) ^ i; k0=kt
    return (X[0]<<(3*w))|(X[1]<<(2*w))|(X[2]<<w)|X[3]
for n in (128,256):
    ok=True
    for r in (1,2,5,46 if n==128 else 74):
        ci=BalletBlockCipher(block_bit_size=n,key_bit_size=n,number_of_rounds=r)
        for _ in range(20):
            p=random.getrandbits(n); key=random.getrandbits(n)
            ok &= ci.evaluate([p,key])==ref(n,p,key,r)
    print(f"independent reference == CLAASP evaluate for {n}/{n}: {ok}")
print("ref full 128/128 TV:", ref(128,tv[0][2],tv[0][3],46)==tv[0][4], " 256/256 TV:", ref(256,tv[2][2],tv[2][3],74)==tv[2][4])
# LM vs brute force, w=5
w=5; M=1<<w; bad=0
for a in range(M):
  for b in range(M):
    cnt=[0]*M
    for x in range(M):
      for y in range(M):
        cnt[(((x^a)+(y^b))%M) ^ ((x+y)%M)]+=1
    for c in range(M):
      l=check_trail.lm(a,b,c,w)
      if cnt[c]==0: bad += l is not None
      else: bad += (l is None) or (2**(2*w-l)!=cnt[c])
print("LM brute-force mismatches (w=5):", bad)
